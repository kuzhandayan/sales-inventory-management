"""The only place that changes stock. Callers must hold the row lock from lock_products()."""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Conflict
from app.models import MovementType, Product, StockMovement, User


def lock_products(db: Session, product_ids: Iterable[int]) -> dict[int, Product]:
    """SELECT ... FOR UPDATE, always in id order so two orders cannot deadlock each other."""
    rows = db.scalars(
        select(Product)
        .where(Product.id.in_(list(product_ids)))
        .order_by(Product.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return {product.id: product for product in rows}


def change_stock(
    db: Session,
    product: Product,
    quantity: int,
    type: MovementType,
    user: User,
    note: str = "",
    order_id: int | None = None,
) -> StockMovement:
    """Change the physical stock and write the matching ledger row."""
    if product.on_hand + quantity < product.reserved:
        message = f"{product.name} has only {product.available} free, so {-quantity} cannot go out."
        if product.reserved:
            message += f" Another {product.reserved} are on hold for orders waiting for approval."
        raise Conflict(message, code="stock_below_reserved")
    product.on_hand += quantity
    movement = StockMovement(
        product=product,
        type=type,
        quantity=quantity,
        balance_after=product.on_hand,
        user=user,
        note=note,
        order_id=order_id,
    )
    db.add(movement)
    return movement


def reserve(product: Product, quantity: int) -> None:
    product.reserved += quantity


def release(product: Product, quantity: int) -> None:
    product.reserved -= quantity
