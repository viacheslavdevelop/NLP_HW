# import io
# import zipfile

# import pytest
# from argon2 import PasswordHasher
# from fastapi.testclient import TestClient

# from app import db
# from app.main import app


# @pytest.fixture
# def client(tmp_path, monkeypatch):
#     monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.sqlite3"))
#     monkeypatch.setenv("ADMIN_USERNAME", "admin")
#     monkeypatch.setenv("ADMIN_PASSWORD", "test-password-12345")
#     with TestClient(app) as test_client:
#         yield test_client


# def login_as_admin(client):
#     token = client.get("/api/auth/csrf").json()["csrf_token"]
#     response = client.post(
#         "/api/auth/login",
#         data={"username": "admin", "password": "test-password-12345"},
#         headers={"X-CSRF-Token": token},
#     )
#     assert response.status_code == 200
#     return client.get("/api/auth/csrf").json()["csrf_token"]


# def test_health_docs_and_anonymous_access(client):
#     assert client.get("/health").json() == {"status": "ok"}
#     assert client.get("/api/docs").status_code == 200
#     assert client.get("/api/pages").status_code == 401


# def test_page_create_read_search_and_xss(client):
#     token = login_as_admin(client)
#     created = client.post(
#         "/api/pages",
#         data={"path": "docs/nlp", "title": "NLP guide", "body_md": "<script>alert(1)</script>\n\n**safe**", "tags": "public,nlp"},
#         headers={"X-CSRF-Token": token},
#     )
#     assert created.status_code == 201
#     page = client.get("/api/pages/docs/nlp").json()
#     assert "<script>" not in page["html"]
#     assert "<strong>safe</strong>" in page["html"]
#     assert client.get("/api/search", params={"q": "nlp"}).json()[0]["path"] == "docs/nlp"


# def test_reader_only_sees_public_pages(client):
#     token = login_as_admin(client)
#     for slug, tags in (("visible", "public"), ("private", "internal")):
#         response = client.post(
#             "/api/pages",
#             data={"path": slug, "title": slug, "body_md": "body", "tags": tags},
#             headers={"X-CSRF-Token": token},
#         )
#         assert response.status_code == 201
#     with db.connect() as connection:
#         connection.execute(
#             "INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
#             ("reader", PasswordHasher().hash("reader-password-123"), "reader"),
#         )
#     csrf_token = client.get("/api/auth/csrf").json()["csrf_token"]
#     assert client.post(
#         "/api/auth/login",
#         data={"username": "reader", "password": "reader-password-123"},
#         headers={"X-CSRF-Token": csrf_token},
#     ).status_code == 200
#     assert [page["path"] for page in client.get("/api/pages").json()] == ["visible"]
#     assert client.get("/api/pages/private").status_code == 404


# def test_html_create_edit_and_export(client):
#     token = login_as_admin(client)
#     assert client.get("/pages/new").status_code == 200
#     response = client.post(
#         "/pages/new",
#         data={"csrf_token": token, "path": "manual/start", "title": "Start", "tags": "public", "body_md": "**hello**"},
#         follow_redirects=False,
#     )
#     assert response.status_code == 303
#     assert client.get("/pages/manual/start").status_code == 200
#     assert client.get("/edit/manual/start").status_code == 200
#     response = client.post(
#         "/edit/manual/start",
#         data={"csrf_token": token, "title": "Updated", "tags": "public", "body_md": "updated body"},
#         follow_redirects=False,
#     )
#     assert response.status_code == 303
#     assert "Updated" in client.get("/pages/manual/start").text
#     archive = client.get("/api/export")
#     assert archive.status_code == 200
#     with zipfile.ZipFile(io.BytesIO(archive.content)) as exported:



# def test_admin_user_management_and_last_admin_guard(client):
#     token = login_as_admin(client)
#     created = client.post(
#         "/api/users",
#         json={"username": "editor_one", "password": "editor-password-123", "role": "editor"},
#         headers={"X-CSRF-Token": token},
#     )
#     assert created.status_code == 201
#     user_id = created.json()["id"]
#     assert client.patch(
#         f"/api/users/{user_id}",
#         json={"role": "reader"},
#         headers={"X-CSRF-Token": token},
#     ).json()["role"] == "reader"
#     assert client.patch(
#         "/api/users/1",
#         json={"role": "editor"},
#         headers={"X-CSRF-Token": token},
#     ).status_code == 400

#         assert "manual/start.md" in exported.namelist()
#         assert "updated body" in exported.read("manual/start.md").decode()

