from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from app.models import MovementType
from app.schemas.common import Money, ReadModel, text
from app.schemas.user import UserRef

MAX_QUANTITY = 1_000_000


class ProductUpdate(BaseModel):
    sku: text(40)
    name: text(150)
    unit: text(20) = "pcs"
    price: Money
    tax_rate: Annotated[Decimal, Field(ge=0, le=100, max_digits=5, decimal_places=2)] = Decimal(18)
    reorder_level: Annotated[int, Field(ge=0, le=MAX_QUANTITY)] = 0
    is_active: bool = True


class ProductCreate(ProductUpdate):
    opening_stock: Annotated[int, Field(ge=0, le=MAX_QUANTITY)] = 0


class ProductOut(ReadModel):
    id: int
    sku: str
    name: str
    unit: str
    price: Decimal
    tax_rate: Decimal
    on_hand: int
    reserved: int
    available: int
    reorder_level: int
    is_active: bool


class ProductRef(ReadModel):
    id: int
    sku: str
    name: str
    unit: str


class StockChangeIn(BaseModel):
    type: Literal[MovementType.RECEIVED, MovementType.CORRECTION]
    quantity: Annotated[int, Field(ge=-MAX_QUANTITY, le=MAX_QUANTITY)]
    note: text(255, min_length=0) = ""

    @model_validator(mode="after")
    def check(self):
        if self.quantity == 0:
            raise ValueError("Quantity cannot be zero")
        if self.type == MovementType.RECEIVED and self.quantity < 0:
            raise ValueError("Received stock must be a positive quantity")
        if self.type == MovementType.CORRECTION and not self.note:
            raise ValueError("Give a reason for the correction")
        return self


class StockMovementOut(ReadModel):
    id: int
    product: ProductRef
    type: MovementType
    quantity: int
    balance_after: int
    order_id: int | None
    user: UserRef
    note: str
    created_at: datetime
