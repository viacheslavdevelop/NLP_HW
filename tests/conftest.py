import os

import pytest
from fastapi.testclient import TestClient

from app.db import init_db


@pytest.fixture()
def db_path(tmp_path):
    """Return a temporary SQLite database path."""
    return str(tmp_path / "test.db")


@pytest.fixture()
def client(db_path):
    """Return a TestClient with a fresh temporary database."""
    os.environ["ADMIN_USERNAME"] = "admin"
    os.environ["ADMIN_PASSWORD"] = "testpassword123456"
    os.environ.pop("SECRET_KEY", None)

    # Patch DB_PATH before the app is created
    import app.db
    import app.security

    app.db.DB_PATH = db_path
    init_db()
    app.security.bootstrap_admin()

    # Re-import app.main to pick up patched DB_PATH
    import importlib

    import app.main
    importlib.reload(app.main)

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def _login(client, username, password):
    """Helper: get CSRF, login, return fresh CSRF token."""
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    client.post(
        "/api/auth/login",
        data={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    # After login the session is cleared and a new CSRF is generated
    return client.get("/api/auth/csrf").json()["csrf_token"]


@pytest.fixture()
def admin_token(client):
    """Log in as admin and return a fresh CSRF token."""
    return _login(client, "admin", "testpassword123456")


@pytest.fixture()
def editor_token(client):
    """Create an editor user, log in, and return a fresh CSRF token."""
    # Create editor via API (need admin session first)
    admin_csrf = _login(client, "admin", "testpassword123456")
    resp = client.post(
        "/api/users",
        json={"username": "editor1", "password": "editorpassword123", "role": "editor"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert resp.status_code == 201
    return _login(client, "editor1", "editorpassword123")


@pytest.fixture()
def reader_token(client):
    """Create a reader user, log in, and return a fresh CSRF token."""
    # Create reader via API (need admin session first)
    admin_csrf = _login(client, "admin", "testpassword123456")
    resp = client.post(
        "/api/users",
        json={"username": "reader1", "password": "readerpassword123", "role": "reader"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert resp.status_code == 201
    return _login(client, "reader1", "readerpassword123")
