import pytest

from .conftest import query


def test_update_changes_whitelisted_fields(client, admin_headers, make_item, db_path):
    item = make_item()
    response = client.put(f"/api/inventory/{item['id']}",
                          json={"price": 24.5, "quantity": 30, "brand": "Example Gin Reserve"},
                          headers=admin_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["price"], body["quantity"], body["brand"]) == (24.5, 30, "Example Gin Reserve")
    assert body["updated_at"] != item["updated_at"]
    row = query(db_path, "SELECT price, quantity, brand FROM inventory WHERE id = ?", (item["id"],))[0]
    assert row == {"price": 24.5, "quantity": 30, "brand": "Example Gin Reserve"}


@pytest.mark.parametrize("payload", [
    {"price": 1.0, "id": "replaced-id"},
    {"created_at": "2000-01-01T00:00:00"},
    {"quantity = 0, price": 1},
    {"price = 0 WHERE 1=1; --": 1},
])
def test_update_rejects_unknown_keys(client, admin_headers, make_item, db_path, payload):
    item = make_item()
    before = query(db_path, "SELECT * FROM inventory")
    response = client.put(f"/api/inventory/{item['id']}", json=payload, headers=admin_headers)
    assert response.status_code == 422
    assert query(db_path, "SELECT * FROM inventory") == before



def test_product_type_is_stored_trimmed_and_lowercase(client, admin_headers, make_item, db_path):
    # Analytics filter on the exact lowercase type, and imports match on it.
    item = make_item(type=" Whiskey ")
    assert item["type"] == "whiskey"
    response = client.put(f"/api/inventory/{item['id']}", json={"type": "GIN"}, headers=admin_headers)
    assert response.status_code == 200, response.text
    assert query(db_path, "SELECT type FROM inventory") == [{"type": "gin"}]
    top = client.get("/api/analytics/top-sellers/gin", headers=admin_headers)
    assert top.status_code == 200


def test_update_rejects_blank_type(client, admin_headers, make_item, db_path):
    item = make_item()
    response = client.put(f"/api/inventory/{item['id']}", json={"type": "   "}, headers=admin_headers)
    assert response.status_code == 422
    assert query(db_path, "SELECT type FROM inventory") == [{"type": "gin"}]

def test_update_rejects_invalid_values(client, admin_headers, make_item):
    item = make_item()
    response = client.put(f"/api/inventory/{item['id']}", json={"quantity": -1}, headers=admin_headers)
    assert response.status_code == 422


def test_update_requires_at_least_one_field(client, admin_headers, make_item):
    item = make_item()
    assert client.put(f"/api/inventory/{item['id']}", json={}, headers=admin_headers).status_code == 400


def test_update_unknown_item_returns_404(client, admin_headers):
    response = client.put("/api/inventory/missing", json={"price": 2.0}, headers=admin_headers)
    assert response.status_code == 404


def test_lowering_quantity_raises_low_stock_alert(client, admin_headers, make_item):
    item = make_item(quantity=20, reorder_level=5)
    client.put(f"/api/inventory/{item['id']}", json={"quantity": 3}, headers=admin_headers)
    alerts = client.get("/api/alerts", headers=admin_headers).json()
    assert [a["inventory_id"] for a in alerts] == [item["id"]]


def test_delete_removes_item_and_resolves_its_alerts(client, admin_headers, make_item, db_path):
    item = make_item(quantity=2, reorder_level=5)
    client.put(f"/api/inventory/{item['id']}", json={"quantity": 1}, headers=admin_headers)
    assert len(client.get("/api/alerts", headers=admin_headers).json()) == 1

    assert client.delete(f"/api/inventory/{item['id']}", headers=admin_headers).status_code == 200
    assert query(db_path, "SELECT id FROM inventory") == []
    assert client.get("/api/alerts", headers=admin_headers).json() == []
    assert client.delete(f"/api/inventory/{item['id']}", headers=admin_headers).status_code == 404
