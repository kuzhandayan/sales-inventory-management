from typing import Literal

from fastapi import APIRouter
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload

from app.core.errors import NotFound
from app.models import MovementType, Product, StockMovement
from app.routers.deps import CurrentManager, CurrentUser, Db, commit_unique, contains, paginate
from app.schemas.common import Page, Paging
from app.schemas.product import (
    ProductCreate,
    ProductOut,
    ProductUpdate,
    StockChangeIn,
    StockMovementOut,
)
from app.services import inventory

router = APIRouter(tags=["products and stock"])

DUPLICATES = {"sku": "Another product already uses this SKU."}


@router.get("/products", response_model=Page[ProductOut])
def list_products(
    db: Db,
    _: CurrentUser,
    paging: Paging,
    search: str = "",
    stock: Literal["all", "low", "out"] = "all",
    active_only: bool = False,
):
    available = Product.on_hand - Product.reserved
    query = select(Product).order_by(Product.name, Product.id)
    if search.strip():
        pattern = contains(search)
        query = query.where(or_(Product.name.like(pattern), Product.sku.like(pattern)))
    if stock == "low":
        query = query.where(Product.is_active, available <= Product.reorder_level)
    elif stock == "out":
        query = query.where(Product.is_active, available == 0)
    if active_only:
        query = query.where(Product.is_active)
    return paginate(db, query, paging)


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(data: ProductCreate, db: Db, manager: CurrentManager):
    product = Product(**data.model_dump(exclude={"opening_stock"}), on_hand=0, reserved=0)
    db.add(product)
    if data.opening_stock:
        inventory.change_stock(
            db, product, data.opening_stock, MovementType.OPENING, manager, "Opening stock"
        )
    commit_unique(db, DUPLICATES)
    return product


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, data: ProductUpdate, db: Db, _: CurrentManager):
    """Stock is not editable here. It only changes through a stock entry or a sale."""
    product = db.get(Product, product_id)
    if product is None:
        raise NotFound("Product not found.")
    for field, value in data.model_dump().items():
        setattr(product, field, value)
    commit_unique(db, DUPLICATES)
    return product


@router.post("/products/{product_id}/stock", response_model=ProductOut)
def change_product_stock(product_id: int, data: StockChangeIn, db: Db, manager: CurrentManager):
    product = inventory.lock_products(db, [product_id]).get(product_id)
    if product is None:
        raise NotFound("Product not found.")
    inventory.change_stock(db, product, data.quantity, data.type, manager, data.note)
    db.commit()
    return product


@router.get("/stock-movements", response_model=Page[StockMovementOut])
def list_stock_movements(
    db: Db,
    _: CurrentManager,
    paging: Paging,
    search: str = "",
    type: MovementType | None = None,
):
    query = (
        select(StockMovement)
        .options(joinedload(StockMovement.product), joinedload(StockMovement.user))
        .order_by(StockMovement.id.desc())
    )
    if search.strip():
        pattern = contains(search)
        query = query.where(
            StockMovement.product.has(or_(Product.name.like(pattern), Product.sku.like(pattern)))
        )
    if type:
        query = query.where(StockMovement.type == type)
    return paginate(db, query, paging)
