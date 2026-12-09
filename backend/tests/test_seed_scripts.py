"""The documented demo logins must work after either seed script runs."""
import asyncio

from fastapi.testclient import TestClient

import database
import server

DEMO_ACCOUNTS = [("admin_2025", "admin123", "admin"), ("employee01", "emp123", "employee")]


def _assert_demo_logins():
    with TestClient(server.app) as client:
        for username, password, role in DEMO_ACCOUNTS:
            response = client.post("/api/auth/login", json={"username": username, "password": password})
            assert response.status_code == 200, (username, response.text)
            assert response.json()["role"] == role


def test_migrate_to_sqlite_demo_logins(tmp_path, monkeypatch):
    import backend.database
    import migrate_to_sqlite

    db_file = str(tmp_path / "seed.db")
    monkeypatch.setattr(backend.database.db, "db_path", db_file)
    monkeypatch.setattr(database.db, "db_path", db_file)
    asyncio.run(migrate_to_sqlite.create_sample_data())
    _assert_demo_logins()


def test_populate_sample_data_demo_logins(tmp_path, monkeypatch):
    import populate_sample_data

    db_file = str(tmp_path / "seed.db")
    monkeypatch.setattr(database.db, "db_path", db_file)
    asyncio.run(populate_sample_data.populate_sample_data())
    _assert_demo_logins()
