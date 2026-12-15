"""Tests run on a real MySQL database, because row locks and constraints are part of the logic."""

import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "mysql+pymysql://godown:godown@localhost:3306/godown_test"
)
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256"
os.environ["APPROVAL_LIMIT"] = "50000"

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.main import app
from app.models import Customer, Product, Role, User
from app.services import mailer

PASSWORD = "Password@1"
PASSWORD_HASH = hash_password(PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def tables():
    assert engine.url.database.endswith("_test"), "Refusing to wipe a non-test database"
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@pytest.fixture(autouse=True)
def clean_database(tables):
    yield
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture(autouse=True)
def outbox(monkeypatch) -> list:
    """Collects emails instead of contacting a mail server."""
    sent = []
    monkeypatch.setattr(mailer, "send_smtp", sent.append)
    return sent


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def users(db) -> dict[str, User]:
    people = {
        "sales": User(name="Sara Sales", email="sara@test.example", role=Role.SALES),
        "other_sales": User(name="Omar Sales", email="omar@test.example", role=Role.SALES),
        "manager": User(name="Maya Manager", email="maya@test.example", role=Role.MANAGER),
        "other_manager": User(name="Nikhil Rao", email="nikhil@test.example", role=Role.MANAGER),
    }
    for user in people.values():
        user.password_hash = PASSWORD_HASH
    db.add_all(people.values())
    db.commit()
    return people


@pytest.fixture
def login(users):
    """login("sales") gives an API client signed in as that user."""

    def _login(who: str) -> TestClient:
        client = TestClient(app)
        response = client.post(
            "/api/auth/login", json={"email": users[who].email, "password": PASSWORD}
        )
        assert response.status_code == 200
        return client

    return _login


@pytest.fixture
def customer(db) -> Customer:
    row = Customer(name="Test Traders", phone="+91 98400 00000")
    db.add(row)
    db.commit()
    return row


@pytest.fixture
def product(db) -> Product:
    """1000 + 18% tax = 1180 each, so 42 cost 49,560 (within limit) and 43 cost 50,740 (above)."""
    row = Product(
        sku="FAN-1", name="Fan", price=Decimal(1000), tax_rate=Decimal(18), on_hand=100, reserved=0
    )
    db.add(row)
    db.commit()
    return row


@pytest.fixture
def order_body(customer, product):
    def _body(quantity: int) -> dict:
        return {
            "customer_id": customer.id,
            "items": [{"product_id": product.id, "quantity": quantity}],
        }

    return _body


@pytest.fixture
def stock(db, product):
    """stock() gives the current (on_hand, reserved) from the database."""

    def _stock() -> tuple[int, int]:
        db.expire_all()
        row = db.get(Product, product.id)
        result = row.on_hand, row.reserved
        db.rollback()
        return result

    return _stock
