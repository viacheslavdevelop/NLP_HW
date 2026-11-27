def test_create_page(client, admin_token):
    """Admin can create a new page."""
    resp = client.post(
        "/api/pages",
        data={"path": "docs/welcome", "title": "Welcome", "body_md": "Hello **world**", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["path"] == "docs/welcome"
    assert data["title"] == "Welcome"


def test_get_page(client, admin_token):
    """Admin can read a created page and HTML is rendered."""
    client.post(
        "/api/pages",
        data={"path": "test/page", "title": "Test", "body_md": "**bold** and *italic*", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/pages/test/page")
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Test"
    assert "<strong>bold</strong>" in data["html"]
    assert "<em>italic</em>" in data["html"]


def test_get_page_not_found(client, admin_token):
    """GET a non-existent page returns 404."""
    resp = client.get("/api/pages/does/not/exist")
    assert resp.status_code == 404


def test_create_duplicate_page(client, admin_token):
    """Creating a page with an existing path returns 409."""
    client.post(
        "/api/pages",
        data={"path": "duplicate", "title": "First", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.post(
        "/api/pages",
        data={"path": "duplicate", "title": "Second", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    assert resp.status_code == 409


def test_update_page(client, admin_token):
    """Admin can update an existing page."""
    client.post(
        "/api/pages",
        data={"path": "update-test", "title": "Original", "body_md": "old", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.put(
        "/api/pages/update-test",
        data={"title": "Updated", "body_md": "new content", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated"
    page = client.get("/api/pages/update-test").json()
    assert page["body_md"] == "new content"
    assert "public" in page["tags"]


def test_update_page_not_found(client, admin_token):
    """Updating a non-existent page returns 404."""
    resp = client.put(
        "/api/pages/no/such/page",
        data={"title": "X", "body_md": "Y", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    assert resp.status_code == 404


def test_delete_page(client, admin_token):
    """Admin can delete a page."""
    client.post(
        "/api/pages",
        data={"path": "to-delete", "title": "Delete me", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.delete("/api/pages/to-delete", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 204
    assert client.get("/api/pages/to-delete").status_code == 404


def test_delete_page_not_found(client, admin_token):
    """Deleting a non-existent page returns 404."""
    resp = client.delete("/api/pages/nope", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 404


def test_invalid_path_rejected(client, admin_token):
    """Paths with dots, dot-dots, or backslashes are rejected."""
    for bad_path in ["../etc", "path/..", "bad\\path", ""]:
        resp = client.post(
            "/api/pages",
            data={"path": bad_path, "title": "X", "body_md": "Y", "tags": ""},
            headers={"X-CSRF-Token": admin_token},
        )
        assert resp.status_code == 422, f"Expected 422 for path={bad_path!r}"


def test_list_pages(client, admin_token):
    """Listing pages returns created pages."""
    client.post(
        "/api/pages",
        data={"path": "list/a", "title": "Page A", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    client.post(
        "/api/pages",
        data={"path": "list/b", "title": "Page B", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/pages")
    assert resp.status_code == 200
    paths = [p["path"] for p in resp.json()]
    assert "list/a" in paths
    assert "list/b" in paths


def test_get_page_tags_success(client, admin_token):
    """GET /api/pages/{path}/tags returns tags for an existing page."""
    client.post(
        "/api/pages",
        data={"path": "tags-test", "title": "Tags Page", "body_md": "body", "tags": "nlp,ml,public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/pages/tags-test/tags")
    assert resp.status_code == 200
    data = resp.json()
    assert data["path"] == "tags-test"
    assert "nlp" in data["tags"]
    assert "ml" in data["tags"]
    assert "public" in data["tags"]


def test_get_page_tags_empty(client, admin_token):
    """GET /api/pages/{path}/tags returns empty list when page has no tags."""
    client.post(
        "/api/pages",
        data={"path": "no-tags", "title": "No Tags", "body_md": "body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/pages/no-tags/tags")
    assert resp.status_code == 200
    data = resp.json()
    assert data["path"] == "no-tags"
    assert data["tags"] == []


def test_get_page_tags_not_found(client, admin_token):
    """GET /api/pages/{path}/tags returns 404 for non-existent page."""
    resp = client.get("/api/pages/nonexistent/tags")
    assert resp.status_code == 404
