from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from sqlalchemy import select

from app.models import Product, StockMovement


def test_order_within_limit_completes_and_deducts_stock(login, order_body, stock, db, outbox):
    response = login("sales").post("/api/orders", json=order_body(42))

    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "completed"
    assert Decimal(order["total"]) == Decimal("49560.00")
    assert order["approval"] is None
    assert stock() == (58, 0)
    movement = db.scalars(select(StockMovement)).one()
    assert (movement.quantity, movement.balance_after) == (-42, 58)
    assert outbox == []


def test_order_exactly_at_limit_needs_no_approval(login, customer, db):
    product = Product(sku="X", name="X", price=Decimal(50000), tax_rate=Decimal(0), on_hand=1)
    db.add(product)
    db.commit()
    body = {"customer_id": customer.id, "items": [{"product_id": product.id, "quantity": 1}]}

    assert login("sales").post("/api/orders", json=body).json()["status"] == "completed"


def test_order_above_limit_holds_stock_and_emails_every_manager(login, order_body, stock, outbox):
    order = login("sales").post("/api/orders", json=order_body(43)).json()

    assert order["status"] == "pending_approval"
    assert stock() == (100, 43)
    assert {email.recipient for email in outbox} == {"maya@test.example", "nikhil@test.example"}
    assert order["number"] in outbox[0].subject
    assert f"/orders/{order['id']}" in outbox[0].body_text


def test_approval_deducts_stock_completes_order_and_emails_creator(
    login, order_body, stock, outbox
):
    order = login("sales").post("/api/orders", json=order_body(50)).json()
    outbox.clear()

    response = login("manager").post(
        f"/api/orders/{order['id']}/decision", json={"decision": "approve"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["approval"]["decided_by"]["name"] == "Maya Manager"
    assert stock() == (50, 0)
    assert [email.recipient for email in outbox] == ["sara@test.example"]
    assert "approved" in outbox[0].subject


def test_rejection_releases_stock_and_emails_the_reason(login, order_body, stock, outbox):
    order = login("sales").post("/api/orders", json=order_body(50)).json()
    outbox.clear()
    url = f"/api/orders/{order['id']}/decision"
    manager = login("manager")

    assert manager.post(url, json={"decision": "reject"}).status_code == 422  # reason is required
    response = manager.post(url, json={"decision": "reject", "comment": "Credit limit crossed"})

    assert response.json()["status"] == "rejected"
    assert stock() == (100, 0)
    assert "Credit limit crossed" in outbox[0].body_text


def test_cancelling_a_waiting_order_clears_it_for_managers(login, order_body, stock, outbox):
    sales, manager = login("sales"), login("manager")
    order = sales.post("/api/orders", json=order_body(50)).json()
    outbox.clear()
    waiting = {"status": "pending_approval"}
    assert manager.get("/api/orders", params=waiting).json()["total"] == 1

    assert manager.post(f"/api/orders/{order['id']}/cancel").status_code == 403
    response = sales.post(f"/api/orders/{order['id']}/cancel")

    assert response.json()["status"] == "cancelled"
    assert response.json()["approval"]["status"] == "withdrawn"
    assert stock() == (100, 0)
    assert manager.get("/api/orders", params=waiting).json()["total"] == 0
    assert manager.get("/api/dashboard").json()["approvals"]["waiting"] == 0
    assert {email.recipient for email in outbox} == {"maya@test.example", "nikhil@test.example"}
    assert all("cancelled" in email.subject for email in outbox)
    late = manager.post(f"/api/orders/{order['id']}/decision", json={"decision": "approve"})
    assert late.status_code == 409


def test_held_stock_cannot_be_sold_to_someone_else(login, order_body, stock):
    sales = login("sales")
    sales.post("/api/orders", json=order_body(90))

    response = sales.post("/api/orders", json=order_body(11))

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "insufficient_stock"
    assert error["details"]["shortages"][0]["available"] == 10
    assert stock() == (100, 90)


def test_failed_order_changes_nothing(login, customer, product, db, stock):
    """The first line is fine and the second is short. Neither may be deducted."""
    short = Product(sku="S", name="Short", price=Decimal(10), tax_rate=Decimal(0), on_hand=1)
    db.add(short)
    db.commit()
    body = {
        "customer_id": customer.id,
        "items": [
            {"product_id": product.id, "quantity": 1},
            {"product_id": short.id, "quantity": 2},
        ],
    }
    sales = login("sales")

    assert sales.post("/api/orders", json=body).status_code == 409
    assert stock() == (100, 0)
    assert sales.get("/api/orders").json()["total"] == 0


def test_manager_cannot_decide_own_order(login, order_body, outbox):
    manager = login("manager")
    order = manager.post("/api/orders", json=order_body(50)).json()

    assert [email.recipient for email in outbox] == ["nikhil@test.example"]
    url = f"/api/orders/{order['id']}/decision"
    assert manager.post(url, json={"decision": "approve"}).status_code == 403
    assert login("other_manager").post(url, json={"decision": "approve"}).status_code == 200


def test_order_keeps_its_price_when_the_product_changes(login, order_body, product):
    order = login("sales").post("/api/orders", json=order_body(1)).json()
    manager = login("manager")
    manager.put(f"/api/products/{product.id}", json={"sku": "FAN-1", "name": "Fan", "price": 5000})

    item = manager.get(f"/api/orders/{order['id']}").json()["items"][0]
    assert Decimal(item["unit_price"]) == 1000


def test_bad_orders_are_rejected(login, order_body, product, customer):
    sales = login("sales")
    line = {"product_id": product.id, "quantity": 1}

    assert sales.post("/api/orders", json=order_body(0)).status_code == 422
    assert (
        sales.post("/api/orders", json={"customer_id": customer.id, "items": []}).status_code == 422
    )
    repeated = {"customer_id": customer.id, "items": [line, line]}
    assert sales.post("/api/orders", json=repeated).status_code == 422
    assert sales.post("/api/orders", json={"customer_id": 0, "items": [line]}).status_code == 404


def test_simultaneous_orders_never_oversell(login, order_body, stock):
    """Ten people order 15 each from 100 in stock. Exactly six can succeed."""
    clients = [login("sales") for _ in range(10)]

    with ThreadPoolExecutor(10) as pool:
        codes = list(
            pool.map(lambda c: c.post("/api/orders", json=order_body(15)).status_code, clients)
        )

    assert sorted(codes) == [201] * 6 + [409] * 4
    assert stock() == (10, 0)


def test_two_managers_deciding_together_only_one_wins(login, order_body, stock, outbox):
    order = login("sales").post("/api/orders", json=order_body(50)).json()
    outbox.clear()
    url = f"/api/orders/{order['id']}/decision"
    requests = [
        (login("manager"), {"decision": "approve"}),
        (login("other_manager"), {"decision": "reject", "comment": "No"}),
    ]

    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(lambda r: r[0].post(url, json=r[1]), requests))

    assert sorted(response.status_code for response in responses) == [200, 409]
    winner = next(r.json()["status"] for r in responses if r.status_code == 200)
    assert stock() == ((50, 0) if winner == "completed" else (100, 0))
    assert len(outbox) == 1
