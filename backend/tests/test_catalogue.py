from decimal import Decimal


def test_product_opening_stock_is_written_to_the_ledger(login):
    manager = login("manager")
    body = {"sku": "NEW", "name": "New", "price": "99.50", "opening_stock": 20}

    assert manager.post("/api/products", json=body).json()["on_hand"] == 20
    movement = manager.get("/api/stock-movements").json()["items"][0]
    assert (movement["type"], movement["quantity"], movement["balance_after"]) == (
        "opening",
        20,
        20,
    )


def test_duplicate_sku_points_at_the_field(login, product):
    body = {"sku": product.sku, "name": "Copy", "price": 1}
    response = login("manager").post("/api/products", json=body)

    assert response.status_code == 409
    assert "sku" in response.json()["error"]["details"]["fields"]


def test_stock_changes(login, product, stock, order_body):
    login("sales").post("/api/orders", json=order_body(50))  # holds 50 of 100
    manager = login("manager")
    url = f"/api/products/{product.id}/stock"

    assert manager.post(url, json={"type": "received", "quantity": 10}).json()["on_hand"] == 110
    too_much = {"type": "correction", "quantity": -61, "note": "Damaged"}
    assert manager.post(url, json=too_much).json()["error"]["code"] == "stock_below_reserved"
    no_reason = {"type": "correction", "quantity": -1}
    assert manager.post(url, json=no_reason).status_code == 422
    assert stock() == (110, 50)


def test_customer_validation(login):
    sales = login("sales")
    good = {"name": "Shop", "phone": "9840011220", "gstin": "33abcde1234f1z5", "email": ""}

    created = sales.post("/api/customers", json=good)
    assert created.status_code == 201
    assert created.json()["gstin"] == "33ABCDE1234F1Z5"
    assert created.json()["email"] is None

    fields = sales.post(
        "/api/customers", json={"name": "  ", "phone": "abc", "gstin": "123"}
    ).json()["error"]["details"]["fields"]
    assert fields.keys() == {"name", "phone", "gstin"}


def test_search_treats_wildcards_as_text(login, product):
    sales = login("sales")
    assert sales.get("/api/products", params={"search": "fan"}).json()["total"] == 1
    assert sales.get("/api/products", params={"search": "%"}).json()["total"] == 0


def test_dashboard_numbers(login, order_body, product):
    sales = login("sales")
    sales.post("/api/orders", json=order_body(2))
    sales.post("/api/orders", json=order_body(50))

    for client in (sales, login("manager")):
        data = client.get("/api/dashboard", params={"days": 7}).json()
        assert Decimal(data["sales_total"]) == 2360
        assert Decimal(data["sales_by_day"][-1]["amount"]) == 2360
        assert len(data["sales_by_day"]) == 7
        assert data["orders_by_status"]["pending_approval"] == 1
        assert data["approvals"]["waiting"] == 1
        assert Decimal(data["approvals"]["waiting_value"]) == 59000

    other = login("other_sales").get("/api/dashboard").json()
    assert Decimal(other["sales_total"]) == 0
    assert other["waiting_orders"] == []
