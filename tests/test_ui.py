import re

from app.db import connect


def _login(client, username="admin", password="testpassword123456"):
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    response = client.post(
        "/api/auth/login",
        data={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    return client.get("/api/auth/csrf").json()["csrf_token"]


def test_login_page_renders(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "MiniWiki" in response.text
    assert 'name="username"' in response.text
    assert "/static/style.css" in response.text


def test_anonymous_home_redirects_to_login(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_home_renders_layout_for_admin(client):
    _login(client)
    response = client.get("/")
    assert response.status_code == 200
    assert "Страницы" in response.text
    assert "Новая страница" in response.text
    assert "Пользователи" in response.text
    assert "/static/app.js" in response.text


def test_home_lists_created_page(client):
    token = _login(client)
    client.post(
        "/pages/new",
        data={
            "csrf_token": token,
            "path": "home-test",
            "title": "Home test page",
            "tags": "public",
            "body_md": "visible on home",
        },
    )

    response = client.get("/")

    assert response.status_code == 200
    assert "Home test page" in response.text
    assert "home-test" in response.text
    assert "Пока пусто" not in response.text


def test_page_form_has_editor_and_preview(client):
    _login(client)
    response = client.get("/pages/new")
    assert response.status_code == 200
    assert "data-markdown-editor" in response.text
    assert "data-markdown-preview" in response.text
    assert "Предпросмотр" in response.text


def test_markdown_preview_is_sanitized(client):
    token = _login(client)
    response = client.post(
        "/pages/preview",
        data={"body_md": "<script>alert(1)</script>\n\n**safe**"},
    )
    assert response.status_code == 200
    assert "<script>" not in response.text
    assert "<strong>safe</strong>" in response.text
    assert token


def test_admin_can_create_user_from_html(client):
    token = _login(client)
    response = client.post(
        "/users",
        data={
            "csrf_token": token,
            "username": "new.reader",
            "password": "readerpassword123",
            "role": "reader",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/users?ok=created"

    with connect() as db:
        created = db.execute("SELECT id, role FROM users WHERE username='new.reader'").fetchone()
    assert created is not None
    assert created["role"] == "reader"

    login = client.post(
        "/api/auth/login",
        data={"username": "new.reader", "password": "readerpassword123"},
        headers={"X-CSRF-Token": client.get("/api/auth/csrf").json()["csrf_token"]},
    )
    assert login.status_code == 200


def test_admin_user_form_rejects_duplicate_and_short_password(client):
    token = _login(client)
    response = client.post(
        "/users",
        data={"csrf_token": token, "username": "admin", "password": "anotherpassword123", "role": "reader"},
    )
    assert response.status_code == 409
    assert "уже существует" in response.text

    response = client.post(
        "/users",
        data={"csrf_token": token, "username": "shorty", "password": "short", "role": "reader"},
    )
    assert response.status_code == 400
    assert "не менее 12" in response.text


def test_editor_cannot_open_users_page(client, editor_token):
    response = client.get("/users")
    assert response.status_code == 403
    assert "Доступ запрещён" in response.text


def test_admin_can_manage_created_user(client):
    token = _login(client)
    client.post(
        "/users",
        data={"csrf_token": token, "username": "managed", "password": "managedpassword123", "role": "reader"},
    )
    with connect() as db:
        user_id = db.execute("SELECT id FROM users WHERE username='managed'").fetchone()["id"]

    response = client.post(
        f"/users/{user_id}/role",
        data={"csrf_token": token, "role": "editor"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    with connect() as db:
        assert db.execute("SELECT role FROM users WHERE id=?", (user_id,)).fetchone()["role"] == "editor"

    response = client.post(
        f"/users/{user_id}/active",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    with connect() as db:
        assert db.execute("SELECT is_active FROM users WHERE id=?", (user_id,)).fetchone()["is_active"] == 0

    response = client.post(
        f"/users/{user_id}/password",
        data={"csrf_token": token, "password": "changedpassword123"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def test_admin_cannot_delete_self(client):
    token = _login(client)
    with connect() as db:
        admin_id = db.execute("SELECT id FROM users WHERE username='admin'").fetchone()["id"]
    response = client.post(
        f"/users/{admin_id}/delete",
        data={"csrf_token": token},
    )
    assert response.status_code == 400
    assert "собственную" in response.text


def test_create_and_delete_page_via_html(client):
    token = _login(client)
    response = client.post(
        "/pages/new",
        data={
            "csrf_token": token,
            "path": "ui/manual",
            "title": "UI Manual",
            "tags": "public, docs",
            "body_md": "# Hello\n\n**bold**",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/pages/ui/manual"

    page = client.get("/pages/ui/manual")
    assert page.status_code == 200
    assert "UI Manual" in page.text
    assert "<strong>bold</strong>" in page.text
    assert "/tags/public" in page.text

    response = client.post(
        "/delete/ui/manual",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert client.get("/pages/ui/manual").status_code == 404


def test_tag_page_lists_matching_pages(client):
    token = _login(client)
    client.post(
        "/pages/new",
        data={"csrf_token": token, "path": "tagged/html", "title": "Tagged HTML", "tags": "public", "body_md": "x"},
    )
    response = client.get("/tags/public")
    assert response.status_code == 200
    assert "Tagged HTML" in response.text


def test_search_page_finds_pages(client):
    token = _login(client)
    client.post(
        "/pages/new",
        data={"csrf_token": token, "path": "search/html", "title": "Searchable page", "tags": "public", "body_md": "unique body"},
    )
    response = client.get("/search", params={"q": "Searchable"})
    assert response.status_code == 200
    assert "Searchable page" in response.text
    assert "search/html" in response.text


def test_users_table_shows_created_user(client):
    token = _login(client)
    client.post(
        "/users",
        data={"csrf_token": token, "username": "visible.user", "password": "visiblepassword123", "role": "editor"},
    )
    response = client.get("/users")
    assert response.status_code == 200
    assert "visible.user" in response.text
    assert "Добавить пользователя" in response.text
    assert re.search(r"/users/\d+/role", response.text)


def test_reader_does_not_see_private_tags(client):
    token = _login(client)
    client.post(
        "/api/users",
        json={"username": "reader.tags", "password": "readerpassword123", "role": "reader"},
        headers={"X-CSRF-Token": token},
    )
    client.post(
        "/api/pages",
        data={"path": "tags/open", "title": "Open", "body_md": "x", "tags": "public, open-tag"},
        headers={"X-CSRF-Token": token},
    )
    client.post(
        "/api/pages",
        data={"path": "tags/secret", "title": "Secret", "body_md": "x", "tags": "secret-tag"},
        headers={"X-CSRF-Token": token},
    )

    _login(client, "reader.tags", "readerpassword123")
    slugs = {tag["slug"] for tag in client.get("/api/tags").json()}
    assert "open-tag" in slugs
    assert "secret-tag" not in slugs
    home = client.get("/")
    assert "open-tag" in home.text
    assert "secret-tag" not in home.text
    assert "tags/secret" not in home.text
