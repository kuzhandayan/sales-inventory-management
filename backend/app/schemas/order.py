from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models import ApprovalStatus, EmailStatus, OrderStatus
from app.schemas.common import ReadModel, text
from app.schemas.customer import CustomerOut, CustomerRef
from app.schemas.product import ProductRef
from app.schemas.user import UserRef


class OrderItemIn(BaseModel):
    product_id: int
    quantity: Annotated[int, Field(gt=0, le=100_000)]


class OrderCreate(BaseModel):
    """There is no price here on purpose. Prices are always read from the database."""

    customer_id: int
    items: Annotated[list[OrderItemIn], Field(min_length=1, max_length=50)]
    notes: text(500, min_length=0) = ""

    @field_validator("items")
    @classmethod
    def no_repeated_products(cls, items: list[OrderItemIn]) -> list[OrderItemIn]:
        if len({item.product_id for item in items}) != len(items):
            raise ValueError("Each product can appear only once")
        return items


class DecisionIn(BaseModel):
    decision: Literal["approve", "reject"]
    comment: text(500, min_length=0) = ""

    @model_validator(mode="after")
    def rejection_needs_reason(self):
        if self.decision == "reject" and not self.comment:
            raise ValueError("Give a reason for the rejection")
        return self


class ApprovalOut(ReadModel):
    status: ApprovalStatus
    limit_amount: Decimal
    requested_at: datetime
    decided_by: UserRef | None
    decided_at: datetime | None
    comment: str


class OrderListItem(ReadModel):
    id: int
    number: str
    customer: CustomerRef
    created_by: UserRef
    status: OrderStatus
    total: Decimal
    created_at: datetime
    approval: ApprovalOut | None


class OrderItemOut(ReadModel):
    id: int
    product: ProductRef
    quantity: int
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal


class OrderEventOut(ReadModel):
    id: int
    message: str
    user: UserRef
    created_at: datetime


class OrderEmailOut(ReadModel):
    id: int
    recipient: str
    subject: str
    status: EmailStatus
    attempts: int
    created_at: datetime
    sent_at: datetime | None


class OrderOut(OrderListItem):
    customer: CustomerOut
    subtotal: Decimal
    tax: Decimal
    notes: str
    completed_at: datetime | None
    items: list[OrderItemOut]
    events: list[OrderEventOut]
    emails: list[OrderEmailOut] = []
    can_decide: bool = False
    can_cancel: bool = False
