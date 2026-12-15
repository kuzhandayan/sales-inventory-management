from fastapi.testclient import TestClient

from app.main import app


def test_login_rejects_wrong_password_and_unknown_email_the_same_way(users):
    client = TestClient(app)
    wrong = client.post("/api/auth/login", json={"email": users["sales"].email, "password": "nope"})
    unknown = client.post(
        "/api/auth/login", json={"email": "ghost@test.example", "password": "nope"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_api_needs_a_session(users):
    client = TestClient(app)
    for path in ("products", "customers", "orders", "dashboard", "users", "stock-movements"):
        assert client.get(f"/api/{path}").status_code == 401


def test_token_cookie_is_http_only(login, users):
    response = TestClient(app).post(
        "/api/auth/login", json={"email": users["sales"].email, "password": "Password@1"}
    )
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "password" not in response.text


def test_sales_users_only_see_their_own_orders(login, order_body):
    order = login("sales").post("/api/orders", json=order_body(1)).json()
    other = login("other_sales")

    assert other.get("/api/orders").json()["total"] == 0
    assert other.get(f"/api/orders/{order['id']}").status_code == 404
    assert login("manager").get("/api/orders").json()["total"] == 1


def test_sales_users_cannot_do_manager_work(login, order_body, product):
    sales = login("sales")
    order = sales.post("/api/orders", json=order_body(50)).json()
    new_product = {"sku": "A", "name": "A", "price": 1}
    new_user = {"name": "A", "email": "a@test.example", "password": "Password@1"}
    stock_change = {"type": "received", "quantity": 5}

    attempts = [
        sales.post(f"/api/orders/{order['id']}/decision", json={"decision": "approve"}),
        sales.post("/api/products", json=new_product),
        sales.post(f"/api/products/{product.id}/stock", json=stock_change),
        sales.get("/api/users"),
        sales.post("/api/users", json=new_user),
    ]
    assert [response.status_code for response in attempts] == [403] * 5


def test_deactivated_user_loses_access_immediately(login, users):
    sales, manager = login("sales"), login("manager")
    body = {"name": "Sara Sales", "role": "sales", "is_active": False}

    assert manager.put(f"/api/users/{users['sales'].id}", json=body).status_code == 200
    assert sales.get("/api/orders").status_code == 401


def test_manager_cannot_lock_themselves_out(login, users):
    body = {"name": "Maya", "role": "sales", "is_active": True}
    response = login("manager").put(f"/api/users/{users['manager'].id}", json=body)
    assert response.status_code == 409
