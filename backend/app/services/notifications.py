"""Builds the workflow emails and saves them to the outbox. Nothing is sent from here."""

from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import ApprovalStatus, EmailMessage, Order, Role, User


def format_inr(amount: Decimal) -> str:
    """1234567.5 -> ₹12,34,567.50"""
    whole, paise = f"{amount:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return f"₹{','.join([*groups, tail])}.{paise}"


_templates = Environment(
    loader=FileSystemLoader(Path(__file__).parent.parent / "templates" / "email"),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)
_templates.filters["inr"] = format_inr


def queue_approval_request(db: Session, order: Order) -> None:
    for manager in _deciding_managers(db, order):
        _queue(
            db,
            order,
            manager,
            subject=f"{order.number} needs your approval, {format_inr(order.total)}",
            template="approval_request",
        )


def queue_cancellation(db: Session, order: Order) -> None:
    """The managers were asked to decide, so tell them it is no longer needed."""
    for manager in _deciding_managers(db, order):
        _queue(
            db,
            order,
            manager,
            subject=f"{order.number} was cancelled, no approval needed",
            template="order_cancelled",
        )


def queue_decision(db: Session, order: Order) -> None:
    approved = order.approval.status == ApprovalStatus.APPROVED
    _queue(
        db,
        order,
        order.created_by,
        subject=f"{order.number} was {'approved' if approved else 'rejected'}",
        template="order_decision",
        approved=approved,
    )


def _deciding_managers(db: Session, order: Order) -> list[User]:
    """Every active manager who is allowed to decide on this order."""
    return db.scalars(
        select(User).where(
            User.role == Role.MANAGER, User.is_active, User.id != order.created_by_id
        )
    ).all()


def _queue(
    db: Session, order: Order, recipient: User, subject: str, template: str, **extra
) -> None:
    context = {
        "order": order,
        "recipient": recipient,
        "url": f"{get_settings().frontend_url.rstrip('/')}/orders/{order.id}",
        **extra,
    }
    db.add(
        EmailMessage(
            order_id=order.id,
            recipient=recipient.email,
            subject=subject,
            body_text=_templates.get_template(f"{template}.txt").render(context),
            body_html=_templates.get_template(f"{template}.html").render(context),
        )
    )
