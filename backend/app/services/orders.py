"""Order rules. Each public function is one database transaction.

create --- total <= limit ----------------------------> completed (stock deducted)
   \\--- total > limit --> pending_approval -- approve --> completed (stock deducted)
                                |-- reject --> rejected  (held stock released)
                                \\-- cancel --> cancelled (held stock released)
"""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import utc_now
from app.core.errors import Conflict, Forbidden, NotFound
from app.models import (
    Approval,
    ApprovalStatus,
    Customer,
    MovementType,
    Order,
    OrderEvent,
    OrderItem,
    OrderStatus,
    Product,
    User,
)
from app.schemas.order import OrderCreate, OrderItemIn
from app.services import inventory, notifications

PAISA = Decimal("0.01")


def _round(amount: Decimal) -> Decimal:
    return amount.quantize(PAISA, rounding=ROUND_HALF_UP)


def _log(db: Session, order: Order, user: User, message: str) -> None:
    db.add(OrderEvent(order_id=order.id, user=user, message=message))


def create_order(db: Session, user: User, data: OrderCreate) -> Order:
    customer = db.get(Customer, data.customer_id)
    if customer is None or not customer.is_active:
        raise NotFound("This customer does not exist or is inactive.")

    # From here until commit nobody else can change stock of these products.
    products = inventory.lock_products(db, [item.product_id for item in data.items])
    _check_items(data.items, products)

    order = Order(customer=customer, created_by=user, notes=data.notes)
    subtotal = tax = Decimal(0)
    for item in data.items:
        product = products[item.product_id]
        line_total = _round(product.price * item.quantity)
        subtotal += line_total
        tax += _round(line_total * product.tax_rate / 100)
        order.items.append(
            OrderItem(
                product=product,
                quantity=item.quantity,
                unit_price=product.price,
                tax_rate=product.tax_rate,
                line_total=line_total,
            )
        )
    order.subtotal, order.tax, order.total = subtotal, tax, subtotal + tax

    limit = get_settings().approval_limit
    needs_approval = order.total > limit
    order.status = OrderStatus.PENDING_APPROVAL if needs_approval else OrderStatus.COMPLETED
    db.add(order)
    db.flush()  # gives the order its id

    if needs_approval:
        for item in order.items:
            inventory.reserve(item.product, item.quantity)
        order.approval = Approval(limit_amount=limit)
        _log(db, order, user, "Created the order and sent it for approval. Stock is on hold.")
        notifications.queue_approval_request(db, order)
    else:
        _log(db, order, user, "Created the order. It is within the limit, so no approval needed.")
        _complete(db, order, user, products)

    db.commit()
    return order


def decide_order(db: Session, manager: User, order_id: int, approve: bool, comment: str) -> Order:
    order = _lock_pending_order(db, order_id)
    if order.created_by_id == manager.id:
        raise Forbidden("You created this order, so another manager has to decide on it.")

    products = inventory.lock_products(db, [item.product_id for item in order.items])
    for item in order.items:
        inventory.release(products[item.product_id], item.quantity)

    order.approval.status = ApprovalStatus.APPROVED if approve else ApprovalStatus.REJECTED
    order.approval.decided_by = manager
    order.approval.decided_at = utc_now()
    order.approval.comment = comment

    if approve:
        _log(
            db, order, manager, "Approved the order." + (f" Comment: {comment}" if comment else "")
        )
        _complete(db, order, manager, products)
    else:
        order.status = OrderStatus.REJECTED
        _log(db, order, manager, f"Rejected the order and released the stock. Reason: {comment}")

    notifications.queue_decision(db, order)
    db.commit()
    return order


def cancel_order(db: Session, user: User, order_id: int) -> Order:
    order = _lock_pending_order(db, order_id)
    if order.created_by_id != user.id:
        raise Forbidden("Only the person who created the order can cancel it.")

    products = inventory.lock_products(db, [item.product_id for item in order.items])
    for item in order.items:
        inventory.release(products[item.product_id], item.quantity)

    order.status = OrderStatus.CANCELLED
    order.approval.status = ApprovalStatus.WITHDRAWN
    _log(db, order, user, "Cancelled the order and released the stock.")
    notifications.queue_cancellation(db, order)
    db.commit()
    return order


def _check_items(items: list[OrderItemIn], products: dict[int, Product]) -> None:
    """Report every problem line at once, so the user fixes the order in one go."""
    missing = [
        item.product_id
        for item in items
        if item.product_id not in products or not products[item.product_id].is_active
    ]
    if missing:
        raise NotFound(
            "Some products do not exist or are no longer sold.", {"product_ids": missing}
        )

    shortages = [
        {
            "product_id": item.product_id,
            "name": products[item.product_id].name,
            "requested": item.quantity,
            "available": products[item.product_id].available,
        }
        for item in items
        if item.quantity > products[item.product_id].available
    ]
    if shortages:
        names = ", ".join(shortage["name"] for shortage in shortages)
        raise Conflict(
            f"Not enough stock for {names}.", {"shortages": shortages}, code="insufficient_stock"
        )


def _complete(db: Session, order: Order, user: User, products: dict[int, Product]) -> None:
    for item in order.items:
        inventory.change_stock(
            db,
            products[item.product_id],
            -item.quantity,
            MovementType.SALE,
            user,
            note=order.number,
            order_id=order.id,
        )
    order.status = OrderStatus.COMPLETED
    order.completed_at = utc_now()
    _log(db, order, user, "Stock updated and order completed.")


def _lock_pending_order(db: Session, order_id: int) -> Order:
    """Lock the order first, so if two managers click at once only the first one wins."""
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if order is None:
        raise NotFound("Order not found.")
    if order.status != OrderStatus.PENDING_APPROVAL:
        raise Conflict(f"{order.number} is already {order.status.value}.", code="order_not_pending")
    return order
