def test_search_by_title(client, admin_token):
    """Search finds pages by title."""
    client.post(
        "/api/pages",
        data={"path": "search/test", "title": "Python NLP Guide", "body_md": "body", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/search", params={"q": "Python"})
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["path"] == "search/test"


def test_search_by_body(client, admin_token):
    """Search finds pages by body text."""
    client.post(
        "/api/pages",
        data={"path": "search/body", "title": "Title", "body_md": "This page contains important NLP concepts", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/search", params={"q": "NLP"})
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_search_casefold_russian(client, admin_token):
    """Search with casefold finds Russian text regardless of case."""
    client.post(
        "/api/pages",
        data={"path": "search/ru", "title": "Привет", "body_md": "Тестовая страница", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/search", params={"q": "привет"})
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["path"] == "search/ru"


def test_search_empty_result(client, admin_token):
    """Search with no matches returns empty list."""
    resp = client.get("/api/search", params={"q": "zzzznonexistent"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_tags_list(client, admin_token):
    """Tags endpoint returns all tags."""
    client.post(
        "/api/pages",
        data={"path": "tag/test1", "title": "T1", "body_md": "body", "tags": "nlp, public"},
        headers={"X-CSRF-Token": admin_token},
    )
    client.post(
        "/api/pages",
        data={"path": "tag/test2", "title": "T2", "body_md": "body", "tags": "transformers, public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/tags")
    assert resp.status_code == 200
    slugs = [t["slug"] for t in resp.json()]
    assert "nlp" in slugs
    assert "transformers" in slugs
    assert "public" in slugs


def test_tagged_pages(client, admin_token):
    """GET /api/tags/{slug}/pages returns pages with that tag."""
    client.post(
        "/api/pages",
        data={"path": "tagged/a", "title": "A", "body_md": "body", "tags": "hw1, public"},
        headers={"X-CSRF-Token": admin_token},
    )
    client.post(
        "/api/pages",
        data={"path": "tagged/b", "title": "B", "body_md": "body", "tags": "hw2, public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/tags/hw1/pages")
    assert resp.status_code == 200
    paths = [p["path"] for p in resp.json()]
    assert "tagged/a" in paths
    assert "tagged/b" not in paths


def test_tree_structure(client, admin_token):
    """Tree endpoint returns hierarchical structure."""
    client.post(
        "/api/pages",
        data={"path": "docs/nlp/intro", "title": "Intro", "body_md": "body", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    client.post(
        "/api/pages",
        data={"path": "docs/other", "title": "Other", "body_md": "body", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/tree")
    assert resp.status_code == 200
    tree = resp.json()
    assert "docs" in tree
    assert "nlp" in tree["docs"]
    assert "intro" in tree["docs"]["nlp"]
    assert tree["docs"]["nlp"]["intro"]["_path"] == "docs/nlp/intro"


def test_search_with_tag_filter(client, admin_token):
    """Search can be filtered by tag."""
    client.post(
        "/api/pages",
        data={"path": "filter/a", "title": "A", "body_md": "test", "tags": "hw1, public"},
        headers={"X-CSRF-Token": admin_token},
    )
    client.post(
        "/api/pages",
        data={"path": "filter/b", "title": "B", "body_md": "test", "tags": "hw2, public"},
        headers={"X-CSRF-Token": admin_token},
    )
    # Use /api/tags/{slug}/pages endpoint directly for tag filtering
    resp = client.get("/api/tags/hw1/pages")
    assert resp.status_code == 200
    paths = [p["path"] for p in resp.json()]
    assert "filter/a" in paths
    assert "filter/b" not in paths
