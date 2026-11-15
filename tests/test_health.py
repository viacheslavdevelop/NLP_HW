def test_health(client):
    """Health check returns 200 without authentication."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_health_is_json(client):
    """Health endpoint returns application/json content type."""
    resp = client.get("/health")
    assert "application/json" in resp.headers["content-type"]
