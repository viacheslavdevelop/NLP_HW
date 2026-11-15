import pytest

XSS_PAYLOADS = [
    "<script>alert('xss')</script>",
    "<img src=x onerror=alert(1)>",
    "<a href='javascript:alert(1)'>click</a>",
    "<iframe src='http://evil.com'></iframe>",
    "<svg onload=alert(1)>",
    "<div onmouseover='alert(1)'>hover</div>",
    "<body onload=alert(1)>",
]


@pytest.mark.parametrize("payload", XSS_PAYLOADS)
def test_xss_payloads_sanitized(client, admin_token, payload):
    """XSS payloads in Markdown body must be stripped from rendered HTML."""
    client.post(
        "/api/pages",
        data={"path": "xss-test", "title": "XSS Test", "body_md": payload, "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/pages/xss-test")
    assert resp.status_code == 200
    html = resp.json()["html"]
    assert "<script>" not in html
    assert "onerror" not in html
    assert "onload" not in html
    assert "onmouseover" not in html
    assert "javascript:" not in html
    assert "<iframe" not in html
    assert "<svg" not in html


def test_safe_markdown_preserved(client, admin_token):
    """Safe Markdown elements should be preserved in rendered HTML."""
    md = "**bold** *italic* `code`\n\n[link](http://example.com)\n\n- list item"
    client.post(
        "/api/pages",
        data={"path": "safe-test", "title": "Safe", "body_md": md, "tags": "public"},
        headers={"X-CSRF-Token": admin_token},
    )
    resp = client.get("/api/pages/safe-test")
    assert resp.status_code == 200
    html = resp.json()["html"]
    assert "<strong>bold</strong>" in html
    assert "<em>italic</em>" in html
    assert "<code>code</code>" in html
    assert 'href="http://example.com"' in html
    assert "<li>list item</li>" in html
