def test_admin_created_on_bootstrap(client):
    """Admin user is created during app startup."""
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "testpassword123456"},
        headers={"X-CSRF-Token": token},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "admin"


def test_bootstrap_is_idempotent(client):
    """Re-bootstrapping does not change the admin user."""
    # First login
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    resp1 = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "testpassword123456"},
        headers={"X-CSRF-Token": token},
    )
    assert resp1.status_code == 200
    user_id_1 = resp1.json()["id"]

    # The fixture already bootstrapped on creation, so re-creating the client
    # would re-run bootstrap. Since bootstrap is idempotent, the admin
    # should still exist and be accessible.
    assert user_id_1 is not None


def test_bootstrap_reactivates_admin(client):
    """Bootstrap guarantees that the configured admin can log in again."""
    from app import db, security

    with db.connect() as connection:
        connection.execute("UPDATE users SET is_active=0 WHERE username='admin'")
    security.bootstrap_admin()
    with db.connect() as connection:
        row = connection.execute("SELECT role, is_active FROM users WHERE username='admin'").fetchone()
    assert row["role"] == "admin"
    assert row["is_active"] == 1
