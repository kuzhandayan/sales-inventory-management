from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.order import OrderListItem
from app.schemas.product import ProductOut


class DaySales(BaseModel):
    day: date
    amount: Decimal
    orders: int


class TopProduct(BaseModel):
    name: str
    sku: str
    unit: str
    quantity: int
    amount: Decimal


class ApprovalSummary(BaseModel):
    waiting: int
    waiting_value: Decimal
    approved: int
    rejected: int


class InventorySummary(BaseModel):
    active_products: int
    stock_value: Decimal
    low_stock: int
    out_of_stock: int


class DashboardOut(BaseModel):
    days: int
    sales_total: Decimal
    previous_sales_total: Decimal
    orders_created: int
    orders_by_status: dict[str, int]
    sales_by_day: list[DaySales]
    top_products: list[TopProduct]
    approvals: ApprovalSummary
    waiting_orders: list[OrderListItem]
    inventory: InventorySummary
    low_stock_products: list[ProductOut]
