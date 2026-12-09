from .conftest import query

MOBILE = "5550100"


def _sale(item, quantity=1, price=20.0, **extra):
    return {"items": [{"inventory_id": item["id"], "quantity": quantity, "price": price}], **extra}


def test_sale_updates_stock_points_alerts_and_employee(client, employee_headers, make_item, db_path):
    item = make_item(quantity=12, reorder_level=10)
    response = client.post("/api/sales", json=_sale(item, quantity=3, customer_mobile=MOBILE),
                           headers=employee_headers)
    assert response.status_code == 200, response.text

    assert query(db_path, "SELECT quantity FROM inventory")[0]["quantity"] == 9
    customer = client.get(f"/api/customers/{MOBILE}", headers=employee_headers).json()
    assert customer["points_balance"] == 60  # $60 sale -> 10 points per full $10
    alerts = client.get("/api/alerts", headers=employee_headers).json()
    assert [a["alert_type"] for a in alerts] == ["low_stock"]
    sale = query(db_path, "SELECT s.total_amount, e.username FROM sales s JOIN employees e ON e.id = s.employee_id")
    assert sale == [{"total_amount": 60.0, "username": "demo_cashier"}]
    top = client.get("/api/analytics/top-sellers/gin", headers=employee_headers).json()
    assert top[0]["total_sold"] == 3


def test_redeeming_within_balance(client, employee_headers, make_item):
    item = make_item(quantity=50)
    client.post("/api/sales", json=_sale(item, quantity=5, customer_mobile=MOBILE), headers=employee_headers)
    response = client.post("/api/sales", json=_sale(item, quantity=1, customer_mobile=MOBILE, points_to_redeem=40),
                           headers=employee_headers)
    assert response.status_code == 200, response.text
    customer = client.get(f"/api/customers/{MOBILE}", headers=employee_headers).json()
    assert customer["points_balance"] == 100 - 40 + 20


def test_redeeming_more_than_balance_is_rejected_and_nothing_is_written(client, employee_headers, make_item, db_path):
    item = make_item(quantity=50)
    client.post("/api/sales", json=_sale(item, quantity=1, customer_mobile=MOBILE), headers=employee_headers)

    response = client.post("/api/sales", json=_sale(item, quantity=2, customer_mobile=MOBILE, points_to_redeem=21),
                           headers=employee_headers)
    assert response.status_code == 400
    assert "has 20" in response.json()["detail"]
    assert len(query(db_path, "SELECT id FROM sales")) == 1
    assert query(db_path, "SELECT quantity FROM inventory")[0]["quantity"] == 49
    assert query(db_path, "SELECT points_balance FROM customers")[0]["points_balance"] == 20


def test_redeeming_for_new_customer_is_rejected_and_customer_not_created(client, employee_headers, make_item, db_path):
    item = make_item()
    response = client.post("/api/sales", json=_sale(item, customer_mobile="5550199", points_to_redeem=10),
                           headers=employee_headers)
    assert response.status_code == 400
    assert query(db_path, "SELECT id FROM customers") == []


def test_redeeming_without_customer_is_rejected(client, employee_headers, make_item):
    item = make_item()
    response = client.post("/api/sales", json=_sale(item, points_to_redeem=10), headers=employee_headers)
    assert response.status_code == 400


def test_failed_sale_rolls_back_every_write(client, employee_headers, make_item, db_path):
    item = make_item(quantity=10)
    sale = {
        "customer_mobile": MOBILE,
        "items": [
            {"inventory_id": item["id"], "quantity": 2, "price": 20.0},
            {"inventory_id": "does-not-exist", "quantity": 1, "price": 5.0},
        ],
    }
    response = client.post("/api/sales", json=sale, headers=employee_headers)
    assert response.status_code == 400
    assert "does-not-exist" in response.json()["detail"]
    # The first item's stock change, the sale row and the new customer were all rolled back
    assert query(db_path, "SELECT quantity FROM inventory")[0]["quantity"] == 10
    assert query(db_path, "SELECT id FROM sales") == []
    assert query(db_path, "SELECT id FROM sale_items") == []
    assert query(db_path, "SELECT id FROM customers") == []


def test_sale_validation(client, employee_headers, make_item):
    item = make_item()
    for bad in [{"items": []}, _sale(item, quantity=0), _sale(item, price=-1), _sale(item, points_to_redeem=-5)]:
        assert client.post("/api/sales", json=bad, headers=employee_headers).status_code == 422, bad
