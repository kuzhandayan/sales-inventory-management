import re

from fastapi import APIRouter, BackgroundTasks
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import NotFound
from app.models import (
    Approval,
    Customer,
    EmailMessage,
    Order,
    OrderEvent,
    OrderItem,
    OrderStatus,
    User,
)
from app.routers.deps import CurrentManager, CurrentUser, Db, contains, paginate
from app.schemas.common import Page, Paging
from app.schemas.order import DecisionIn, OrderCreate, OrderListItem, OrderOut
from app.services import orders as order_service
from app.services.mailer import deliver_due_emails

router = APIRouter(prefix="/orders", tags=["orders"])

LIST_OPTIONS = (
    joinedload(Order.customer),
    joinedload(Order.created_by),
    joinedload(Order.approval).joinedload(Approval.decided_by),
)


def _order_detail(db: Session, order_id: int, user: User) -> OrderOut:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .options(
            *LIST_OPTIONS,
            selectinload(Order.items).joinedload(OrderItem.product),
            selectinload(Order.events).joinedload(OrderEvent.user),
        )
        .execution_options(populate_existing=True)
    )
    # Same answer for "missing" and "not yours", so ids cannot be probed.
    if order is None or not (user.is_manager or order.created_by_id == user.id):
        raise NotFound("Order not found.")

    detail = OrderOut.model_validate(order)
    detail.emails = db.scalars(
        select(EmailMessage).where(EmailMessage.order_id == order.id).order_by(EmailMessage.id)
    ).all()
    pending = order.status == OrderStatus.PENDING_APPROVAL
    is_creator = order.created_by_id == user.id
    detail.can_decide = pending and user.is_manager and not is_creator
    detail.can_cancel = pending and is_creator
    return detail


@router.get("", response_model=Page[OrderListItem])
def list_orders(
    db: Db,
    user: CurrentUser,
    paging: Paging,
    search: str = "",
    status: OrderStatus | None = None,
):
    query = select(Order).options(*LIST_OPTIONS).order_by(Order.id.desc())
    if not user.is_manager:
        query = query.where(Order.created_by_id == user.id)
    if status:
        query = query.where(Order.status == status)
    if search.strip():
        matches = [Order.customer.has(Customer.name.like(contains(search)))]
        # "SO-00012", "so12" and "12" all find order 12.
        if number := re.fullmatch(r"(?:so-?)?0*(\d{1,9})", search.strip(), re.IGNORECASE):
            matches.append(Order.id == int(number[1]))
        query = query.where(or_(*matches))
    return paginate(db, query, paging)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Db, user: CurrentUser):
    return _order_detail(db, order_id, user)


@router.post("", response_model=OrderOut, status_code=201)
def create_order(data: OrderCreate, db: Db, user: CurrentUser, tasks: BackgroundTasks):
    order = order_service.create_order(db, user, data)
    tasks.add_task(deliver_due_emails)
    return _order_detail(db, order.id, user)


@router.post("/{order_id}/decision", response_model=OrderOut)
def decide_order(
    order_id: int, data: DecisionIn, db: Db, manager: CurrentManager, tasks: BackgroundTasks
):
    order_service.decide_order(db, manager, order_id, data.decision == "approve", data.comment)
    tasks.add_task(deliver_due_emails)
    return _order_detail(db, order_id, manager)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: Db, user: CurrentUser, tasks: BackgroundTasks):
    order_service.cancel_order(db, user, order_id)
    tasks.add_task(deliver_due_emails)
    return _order_detail(db, order_id, user)
