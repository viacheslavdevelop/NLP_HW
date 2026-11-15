def test_api_docs_available(client):
    """OpenAPI docs are accessible at /api/docs."""
    resp = client.get("/api/docs")
    assert resp.status_code == 200


def test_openapi_json_schema(client):
    """OpenAPI JSON schema is available and contains key paths."""
    resp = client.get("/api/openapi.json")
    assert resp.status_code == 200
    schema = resp.json()
    paths = schema.get("paths", {})
    # Check that key API endpoints are documented
    assert "/health" in paths
    assert "/api/pages" in paths
    assert "/api/auth/csrf" in paths
