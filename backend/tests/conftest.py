"""Shared fixtures: a fresh SQLite file per test and authenticated clients."""
import os
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
SAMPLE_DATA_DIR = REPO_ROOT / "sample_data"

# server.py and database.py are imported as top-level modules; the seed scripts
# live in the repository root.
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(REPO_ROOT))

# Must be set before server.py is imported (it refuses to start without a key).
TEST_JWT_SECRET = "test-only-signing-key-not-used-anywhere-else"
os.environ["JWT_SECRET_KEY"] = TEST_JWT_SECRET
os.environ.setdefault("DATABASE_URL", "sqlite:///./pytest-unused.db")

import database  # noqa: E402
import server  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

# Cheap bcrypt work factor for accounts created by the tests (seed scripts keep theirs)
server.pwd_context.update(bcrypt__rounds=4)


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "store.db"
    monkeypatch.setattr(database.db, "db_path", str(path))
    return path


@pytest.fixture
def client(db_path):
    # Entering the context runs the startup hook, which creates the tables.
    with TestClient(server.app) as test_client:
        yield test_client


def insert_employee(db_path, username, password, role):
    employee_id = str(uuid.uuid4())
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO employees (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (employee_id, username, server.get_password_hash(password), role,
             datetime.now(timezone.utc).isoformat()),
        )
    return employee_id


def login(client, username, password):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client, db_path):
    insert_employee(db_path, "demo_admin", "admin-pass", "admin")
    return login(client, "demo_admin", "admin-pass")


@pytest.fixture
def employee_headers(client):
    response = client.post("/api/auth/register", json={"username": "demo_cashier", "password": "cashier-pass"})
    assert response.status_code == 200, response.text
    return login(client, "demo_cashier", "cashier-pass")


def query(db_path, sql, params=()):
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


@pytest.fixture
def make_item(client, admin_headers):
    def _make_item(**overrides):
        payload = {"brand": "Example Gin", "size_ml": 750, "type": "gin",
                   "quantity": 20, "reorder_level": 5, "price": 20.0, **overrides}
        response = client.post("/api/inventory", json=payload, headers=admin_headers)
        assert response.status_code == 200, response.text
        return response.json()
    return _make_item
