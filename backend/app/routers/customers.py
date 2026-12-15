from fastapi import APIRouter
from sqlalchemy import or_, select

from app.core.errors import NotFound
from app.models import Customer
from app.routers.deps import CurrentUser, Db, commit_unique, contains, paginate
from app.schemas.common import Page, Paging
from app.schemas.customer import CustomerIn, CustomerOut

router = APIRouter(prefix="/customers", tags=["customers"])

DUPLICATES = {
    "email": "Another customer already uses this email.",
    "gstin": "Another customer already uses this GSTIN.",
}


@router.get("", response_model=Page[CustomerOut])
def list_customers(
    db: Db, _: CurrentUser, paging: Paging, search: str = "", active_only: bool = False
):
    query = select(Customer).order_by(Customer.name, Customer.id)
    if search.strip():
        pattern = contains(search)
        query = query.where(
            or_(
                Customer.name.like(pattern),
                Customer.phone.like(pattern),
                Customer.email.like(pattern),
                Customer.gstin.like(pattern),
            )
        )
    if active_only:
        query = query.where(Customer.is_active)
    return paginate(db, query, paging)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(data: CustomerIn, db: Db, _: CurrentUser):
    customer = Customer(**data.model_dump())
    db.add(customer)
    commit_unique(db, DUPLICATES)
    return customer


@router.put("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: int, data: CustomerIn, db: Db, _: CurrentUser):
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise NotFound("Customer not found.")
    for field, value in data.model_dump().items():
        setattr(customer, field, value)
    commit_unique(db, DUPLICATES)
    return customer
