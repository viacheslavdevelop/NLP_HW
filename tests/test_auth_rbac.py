def test_anonymous_cannot_access_api(client):
    """Anonymous user gets 401 on protected API endpoints."""
    assert client.get("/api/pages").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_login_returns_user(client):
    """Login with correct credentials returns user info."""
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "testpassword123456"},
        headers={"X-CSRF-Token": token},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "admin"
    assert data["role"] == "admin"


def test_login_wrong_password(client):
    """Login with wrong password returns 401."""
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "wrongpassword"},
        headers={"X-CSRF-Token": token},
    )
    assert resp.status_code == 401


def test_login_wrong_username(client):
    """Login with non-existent username returns 401."""
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        data={"username": "nobody", "password": "somepassword12345"},
        headers={"X-CSRF-Token": token},
    )
    assert resp.status_code == 401


def test_csrf_required(client, admin_token):
    """State-changing requests without CSRF token return 403 (authenticated but no token)."""
    # After admin login, send a POST without CSRF header
    resp = client.post(
        "/api/pages",
        data={"path": "no-csrf", "title": "X", "body_md": "Y", "tags": ""},
    )
    assert resp.status_code == 403


def test_csrf_invalid_token(client, admin_token):
    """State-changing requests with invalid CSRF token return 403."""
    resp = client.post(
        "/api/pages",
        data={"path": "bad-csrf", "title": "X", "body_md": "Y", "tags": ""},
        headers={"X-CSRF-Token": "invalid-token"},
    )
    assert resp.status_code == 403


def test_logout(client, admin_token):
    """Logout clears the session."""
    resp = client.post("/api/auth/logout", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 204
    # After logout, protected endpoints should return 401
    assert client.get("/api/pages").status_code == 401


def test_me_returns_current_user(client, admin_token):
    """GET /api/auth/me returns current user info."""
    resp = client.get("/api/auth/me")
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "admin"
    assert data["role"] == "admin"


def test_reader_only_sees_public_pages(client):
    """Reader can only see pages tagged 'public'."""
    # Create reader user as admin first
    admin_csrf = _login(client, "admin", "testpassword123456")
    resp = client.post(
        "/api/users",
        json={"username": "reader1", "password": "readerpassword123", "role": "reader"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert resp.status_code == 201
    # Create both pages as admin
    client.post(
        "/api/pages",
        data={"path": "public-page", "title": "Public", "body_md": "visible", "tags": "public"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    client.post(
        "/api/pages",
        data={"path": "private-page", "title": "Private", "body_md": "hidden", "tags": "internal"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    # Logout admin to clear session
    client.post("/api/auth/logout", headers={"X-CSRF-Token": admin_csrf})
    # Now log in as reader
    _login(client, "reader1", "readerpassword123")
    # Reader lists pages
    resp = client.get("/api/pages")
    assert resp.status_code == 200
    paths = [p["path"] for p in resp.json()]
    assert "public-page" in paths
    assert "private-page" not in paths
    # Reader cannot access private page directly
    assert client.get("/api/pages/private-page").status_code == 404


def _login(client, username, password):
    """Helper: get CSRF, login, return fresh CSRF token."""
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    client.post(
        "/api/auth/login",
        data={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    return client.get("/api/auth/csrf").json()["csrf_token"]


def test_editor_can_create_and_update(client, editor_token):
    """Editor can create and update pages."""
    resp = client.post(
        "/api/pages",
        data={"path": "editor-page", "title": "Editor Page", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": editor_token},
    )
    assert resp.status_code == 201
    resp = client.put(
        "/api/pages/editor-page",
        data={"title": "Updated", "body_md": "updated", "tags": ""},
        headers={"X-CSRF-Token": editor_token},
    )
    assert resp.status_code == 200


def test_editor_cannot_export(client, editor_token):
    """Editor cannot access export endpoint."""
    resp = client.get("/api/export", headers={"X-CSRF-Token": editor_token})
    assert resp.status_code == 403


def test_editor_cannot_manage_users(client, editor_token):
    """Editor cannot access user management endpoints."""
    assert client.get("/api/users", headers={"X-CSRF-Token": editor_token}).status_code == 403
    assert client.post("/api/users", json={"username": "x", "password": "x" * 12, "role": "reader"}, headers={"X-CSRF-Token": editor_token}).status_code == 403
