from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, select, text
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import utc_now
from app.models import Approval, ApprovalStatus, Order, OrderItem, OrderStatus, Product, User
from app.schemas.dashboard import (
    ApprovalSummary,
    DashboardOut,
    DaySales,
    InventorySummary,
    TopProduct,
)


def build_dashboard(db: Session, user: User, days: int) -> DashboardOut:
    """Managers see the whole business. Sales users see their own orders."""
    scope = [] if user.is_manager else [Order.created_by_id == user.id]
    completed = [Order.status == OrderStatus.COMPLETED, *scope]

    zone = ZoneInfo(get_settings().business_timezone)
    today = utc_now().astimezone(zone).date()
    first_day = today - timedelta(days=days - 1)
    start = datetime.combine(first_day, time.min, zone)
    previous_start = start - timedelta(days=days)

    sales_by_day = _sales_by_day(db, completed, start, days)
    previous_total = db.scalar(
        select(func.coalesce(func.sum(Order.total), 0)).where(
            *completed, Order.completed_at >= previous_start, Order.completed_at < start
        )
    )
    by_status = dict(
        db.execute(
            select(Order.status, func.count())
            .where(*scope, Order.created_at >= start)
            .group_by(Order.status)
        ).all()
    )

    return DashboardOut(
        days=days,
        sales_total=sum((day.amount for day in sales_by_day), Decimal(0)),
        previous_sales_total=previous_total,
        orders_created=sum(by_status.values()),
        orders_by_status={status.value: by_status.get(status, 0) for status in OrderStatus},
        sales_by_day=sales_by_day,
        top_products=_top_products(db, completed, start),
        approvals=_approvals(db, scope, start),
        waiting_orders=db.scalars(
            select(Order)
            .where(Order.status == OrderStatus.PENDING_APPROVAL, *scope)
            .options(
                joinedload(Order.customer),
                joinedload(Order.created_by),
                joinedload(Order.approval).joinedload(Approval.decided_by),
            )
            .order_by(Order.created_at)
            .limit(5)
        ).all(),
        inventory=_inventory(db),
        low_stock_products=db.scalars(
            select(Product)
            .where(*_low_stock())
            .order_by(Product.on_hand - Product.reserved - Product.reorder_level)
            .limit(6)
        ).all(),
    )


def _sales_by_day(db: Session, completed: list, start: datetime, days: int) -> list[DaySales]:
    # Timestamps are stored in UTC. Shift them so a 1 am sale in India lands on the right day.
    offset_minutes = int(start.utcoffset().total_seconds() // 60)
    local_day = cast(func.timestampadd(text("MINUTE"), offset_minutes, Order.completed_at), Date)
    rows = db.execute(
        select(local_day, func.sum(Order.total), func.count())
        .where(*completed, Order.completed_at >= start)
        .group_by(local_day)
    )
    found = {day: (amount, count) for day, amount, count in rows}

    result = []
    for index in range(days):  # days without sales are part of the chart too
        day = start.date() + timedelta(days=index)
        amount, count = found.get(day, (Decimal(0), 0))
        result.append(DaySales(day=day, amount=amount, orders=count))
    return result


def _top_products(db: Session, completed: list, start: datetime) -> list[TopProduct]:
    amount = func.sum(OrderItem.line_total)
    rows = db.execute(
        select(Product.name, Product.sku, Product.unit, func.sum(OrderItem.quantity), amount)
        .join(OrderItem.product)
        .join(OrderItem.order)
        .where(*completed, Order.completed_at >= start)
        .group_by(Product.id)
        .order_by(amount.desc())
        .limit(5)
    )
    return [
        TopProduct(name=name, sku=sku, unit=unit, quantity=int(quantity), amount=total)
        for name, sku, unit, quantity, total in rows
    ]


def _approvals(db: Session, scope: list, start: datetime) -> ApprovalSummary:
    waiting, waiting_value = db.execute(
        select(func.count(), func.coalesce(func.sum(Order.total), 0)).where(
            Order.status == OrderStatus.PENDING_APPROVAL, *scope
        )
    ).one()
    decided = dict(
        db.execute(
            select(Approval.status, func.count())
            .join(Approval.order)
            .where(*scope, Approval.decided_at >= start)
            .group_by(Approval.status)
        ).all()
    )
    return ApprovalSummary(
        waiting=waiting,
        waiting_value=waiting_value,
        approved=decided.get(ApprovalStatus.APPROVED, 0),
        rejected=decided.get(ApprovalStatus.REJECTED, 0),
    )


def _low_stock() -> list:
    return [Product.is_active, Product.on_hand - Product.reserved <= Product.reorder_level]


def _inventory(db: Session) -> InventorySummary:
    def count(*where) -> int:
        return db.scalar(select(func.count()).select_from(Product).where(*where))

    return InventorySummary(
        active_products=count(Product.is_active),
        stock_value=db.scalar(
            select(func.coalesce(func.sum(Product.on_hand * Product.price), 0)).where(
                Product.is_active
            )
        ),
        low_stock=count(*_low_stock()),
        out_of_stock=count(Product.is_active, Product.on_hand == Product.reserved),
    )
