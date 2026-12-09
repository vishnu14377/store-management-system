import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.routing import APIRoute

import server
from .conftest import BACKEND_DIR, TEST_JWT_SECRET, query

PROTECTED_ROUTES = [
    (method, route.path)
    for route in server.app.routes
    if isinstance(route, APIRoute) and route.path.startswith("/api") and not route.path.startswith("/api/auth")
    for method in route.methods
]

ADMIN_ONLY = [
    ("POST", "/api/inventory"),
    ("PUT", "/api/inventory/some-id"),
    ("DELETE", "/api/inventory/some-id"),
    ("POST", "/api/invoices/process"),
    ("POST", "/api/sales/process-report"),
]


def _url(path):
    return path.replace("{item_id}", "x").replace("{mobile_number}", "5550100") \
        .replace("{category}", "gin").replace("{alert_id}", "x")


def test_every_non_auth_route_is_listed():
    assert len(PROTECTED_ROUTES) == 16


@pytest.mark.parametrize("method,path", PROTECTED_ROUTES)
def test_non_auth_routes_reject_missing_token(client, method, path):
    response = client.request(method, _url(path))
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_rejects_malformed_and_wrongly_signed_tokens(client, admin_headers):
    assert client.get("/api/inventory", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401
    forged = jwt.encode({"sub": "demo_admin", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
                        "some-other-key-of-sufficient-length", algorithm="HS256")
    assert client.get("/api/inventory", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    assert client.get("/api/inventory", headers=admin_headers).status_code == 200


def test_rejects_expired_token(client, admin_headers):
    expired = server.create_access_token({"sub": "demo_admin", "role": "admin"},
                                         expires_delta=timedelta(seconds=-5))
    response = client.get("/api/inventory", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Token expired"


def test_rejects_token_without_expiry(client, admin_headers):
    no_exp = jwt.encode({"sub": "demo_admin"}, TEST_JWT_SECRET, algorithm="HS256")
    assert client.get("/api/inventory", headers={"Authorization": f"Bearer {no_exp}"}).status_code == 401


def test_rejects_token_for_deleted_account(client, db_path, admin_headers):
    import sqlite3
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM employees WHERE username = 'demo_admin'")
    assert client.get("/api/inventory", headers=admin_headers).status_code == 401


def test_login_token_expires(client, admin_headers):
    token = admin_headers["Authorization"].split()[1]
    claims = jwt.decode(token, TEST_JWT_SECRET, algorithms=["HS256"])
    lifetime = claims["exp"] - claims["iat"]
    assert lifetime == server.ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_register_ignores_requested_admin_role(client, db_path):
    response = client.post("/api/auth/register",
                           json={"username": "new_user", "password": "secret-pass", "role": "admin"})
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "employee"
    assert "password_hash" not in body
    assert query(db_path, "SELECT role FROM employees WHERE username = 'new_user'") == [{"role": "employee"}]
    login_body = client.post("/api/auth/login", json={"username": "new_user", "password": "secret-pass"}).json()
    assert login_body["role"] == "employee"


def test_register_rejects_duplicate_username(client):
    payload = {"username": "dup_user", "password": "secret-pass"}
    assert client.post("/api/auth/register", json=payload).status_code == 200
    assert client.post("/api/auth/register", json=payload).status_code == 400


def test_login_rejects_wrong_password(client, admin_headers):
    response = client.post("/api/auth/login", json={"username": "demo_admin", "password": "wrong"})
    assert response.status_code == 401


@pytest.mark.parametrize("method,path", ADMIN_ONLY)
def test_admin_only_routes_forbid_employees(client, employee_headers, method, path):
    response = client.request(method, path, headers=employee_headers)
    assert response.status_code == 403
    assert response.json()["detail"] == "Admin role required"


def test_employee_can_use_point_of_sale_routes(client, employee_headers, make_item):
    item = make_item()
    for path in ["/api/inventory", "/api/customers", "/api/sales", "/api/alerts",
                 "/api/dashboard/stats", "/api/analytics/top-sellers/gin"]:
        assert client.get(path, headers=employee_headers).status_code == 200, path
    sale = {"items": [{"inventory_id": item["id"], "quantity": 1, "price": 20.0}]}
    assert client.post("/api/sales", json=sale, headers=employee_headers).status_code == 200


def _clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if k not in ("JWT_SECRET_KEY", "DATABASE_URL")}
    env.update(extra)
    return env


def test_server_refuses_to_start_without_jwt_secret(tmp_path):
    # An empty value is set explicitly so a developer's backend/.env cannot fill it in.
    result = subprocess.run(
        [sys.executable, "-c", "import server"],
        cwd=BACKEND_DIR, env=_clean_env(JWT_SECRET_KEY=""), capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "JWT_SECRET_KEY is not set" in result.stderr


def test_database_url_is_read_from_backend_env_file(tmp_path):
    backend_copy = tmp_path / "backend"
    backend_copy.mkdir()
    shutil.copy(BACKEND_DIR / "database.py", backend_copy / "database.py")
    expected = tmp_path / "from-dotenv.db"
    (backend_copy / ".env").write_text(f"DATABASE_URL=sqlite:///{expected}\n")
    result = subprocess.run(
        [sys.executable, "-c", "import database; print(database.db.db_path)"],
        cwd=backend_copy, env=_clean_env(), capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(expected)


def test_cors_does_not_allow_credentials(client):
    # Auth is header based, so the default "*" origin is never combined with
    # Access-Control-Allow-Credentials; browsers then refuse credentialed reads.
    origin = {"Origin": "https://untrusted.example.com"}
    preflight = client.options("/api/inventory", headers={
        **origin, "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization"})
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "*"
    assert "access-control-allow-credentials" not in preflight.headers
    with_cookie = client.get("/api/inventory", headers={**origin, "Cookie": "session=abc"})
    assert "access-control-allow-credentials" not in with_cookie.headers
