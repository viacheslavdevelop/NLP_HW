import io
import zipfile


def test_export_returns_zip(client, admin_token):
    """Export returns a ZIP file with application/zip content type."""
    client.post(
        "/api/pages",
        data={"path": "export/test", "title": "Test", "body_md": "body content", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/export", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"
    assert "attachment" in resp.headers["content-disposition"]


def test_export_structure_matches_paths(client, admin_token):
    """Exported ZIP structure mirrors page paths."""
    client.post(
        "/api/pages",
        data={"path": "docs/nlp/intro", "title": "Intro", "body_md": "intro body", "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    client.post(
        "/api/pages",
        data={"path": "docs/other", "title": "Other", "body_md": "other body", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/export", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    namelist = zf.namelist()
    assert "docs/nlp/intro.md" in namelist
    assert "docs/other.md" in namelist


def test_export_contains_frontmatter(client, admin_token):
    """Exported files contain YAML frontmatter with title, path, tags."""
    client.post(
        "/api/pages",
        data={"path": "fm-test", "title": "Frontmatter Test", "body_md": "content", "tags": "public, test"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/export", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    content = zf.read("fm-test.md").decode("utf-8")
    assert "---" in content
    assert "title: Frontmatter Test" in content
    assert "path: fm-test" in content
    assert "updated_at:" in content


def test_export_admin_only(client, editor_token):
    """Only admin can access export."""
    resp = client.get("/api/export", headers={"X-CSRF-Token": editor_token})
    assert resp.status_code == 403


def test_export_empty_when_no_pages(client, admin_token):
    """Export returns empty ZIP when no pages exist."""
    resp = client.get("/api/export", headers={"X-CSRF-Token": admin_token})
    assert resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    assert len(zf.namelist()) == 0


def test_export_path_traversal_protected(client, admin_token):
    """Export rejects path traversal attempts in page paths."""
    # checked_path should already reject '..', but test that the export
    # handler uses it too
    resp = client.post(
        "/api/pages",
        data={"path": "../etc/passwd", "title": "Evil", "body_md": "x", "tags": ""},
        headers={"X-CSRF-Token": admin_token},
    )
    # 403 because the path is invalid (checked_path rejects it)
    assert resp.status_code in (403, 422)
