from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utc_now
from app.models.types import enum_column
from app.models.user import User


class Product(Base):
    """`on_hand` is what is physically in the store. `reserved` is the part of it
    held by orders waiting for approval. Only the difference can be sold."""

    __tablename__ = "products"
    __table_args__ = (
        # Last line of defence: even a bug in the code cannot oversell.
        CheckConstraint("reserved >= 0 AND reserved <= on_hand", name="stock_valid"),
        CheckConstraint("price > 0", name="price_positive"),
        CheckConstraint("tax_rate >= 0 AND tax_rate <= 100", name="tax_rate_valid"),
        CheckConstraint("reorder_level >= 0", name="reorder_level_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(150), index=True)
    unit: Mapped[str] = mapped_column(String(20), default="pcs")
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("18"))
    on_hand: Mapped[int] = mapped_column(default=0)
    reserved: Mapped[int] = mapped_column(default=0)
    reorder_level: Mapped[int] = mapped_column(default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    @property
    def available(self) -> int:
        return self.on_hand - self.reserved


class MovementType(StrEnum):
    OPENING = "opening"
    RECEIVED = "received"
    CORRECTION = "correction"
    SALE = "sale"


class StockMovement(Base):
    """Append-only ledger: one row for every change to `Product.on_hand`."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("quantity <> 0", name="quantity_not_zero"),
        Index("ix_stock_movements_product_created", "product_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    type: Mapped[MovementType] = mapped_column(enum_column(MovementType))
    quantity: Mapped[int]  # positive in, negative out
    balance_after: Mapped[int]
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, index=True)

    product: Mapped[Product] = relationship()
    user: Mapped[User] = relationship()
