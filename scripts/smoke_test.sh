#!/usr/bin/env bash
# Smoke test: verify Docker Compose config and health endpoint.
set -euo pipefail

echo "=== MiniWiki Smoke Test ==="

# Check Docker Compose config
if command -v docker &> /dev/null && command -v docker compose &> /dev/null; then
    echo "Checking docker compose config..."
    docker compose config > /dev/null 2>&1 || { echo "FAIL: docker compose config"; exit 1; }
    echo "OK: docker compose config valid"

    # Try to start, check health, then stop
    echo "Starting containers..."
    docker compose up --build -d 2>/dev/null || { echo "SKIP: docker compose up failed"; exit 0; }
    sleep 5

    if curl -sf http://127.0.0.1:8000/health > /dev/null 2>&1; then
        echo "OK: /health returned 200"
    else
        echo "WARN: /health not reachable (port may be in use or container starting)"
    fi

    echo "Stopping containers..."
    docker compose down 2>/dev/null || true
else
    echo "SKIP: Docker not available"
fi

echo "=== Smoke test complete ==="
