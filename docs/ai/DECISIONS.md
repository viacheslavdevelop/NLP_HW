# Decisions

## DEC-001 — SQLite and direct SQL

Use SQLite with parameterized `sqlite3` statements for the MVP to keep deployment self-contained. The plan preferred SQLAlchemy; this deviation avoids adding an ORM layer and should be reviewed before final submission.

## DEC-002 — Signed cookie sessions

Use Starlette's signed session cookie with server-side role lookup on each request. State-changing endpoints require a CSRF token.

## DEC-003 — Synchronous API handlers

Use synchronous FastAPI handlers around the synchronous SQLite driver.

## DEC-004 — Local static assets

Keep frontend assets local; do not depend on CDNs or a Node build.

## DEC-005 — Jinja2 templates and local vanilla JS UI

Replace inline f-string HTML with Jinja2 templates under `app/templates/` and a small local `app/static/app.js`. The templates provide a neutral layout, sidebar tree, tags, admin user forms, and a Markdown preview fed by a sanitized server endpoint. Vanilla JS handles mobile navigation, destructive-action confirmation, and debounced preview. Alternatives were keeping inline HTML (poor maintainability) or adding HTMX/React (new dependency/build, not justified). All assets remain local, so no CDN or build pipeline is required.

## DEC-006 — Remove unused SQLAlchemy dependency

Remove `sqlalchemy` from `requirements.txt`. The implementation uses the standard-library `sqlite3` module with parameterized SQL, so the ORM dependency was never imported and only increased the installation footprint. This confirms DEC-001 and removes the inconsistency between the declared stack and the actual code.

## DEC-007 — Remove unused pydantic-settings dependency

Remove `pydantic-settings` from `requirements.txt`. The application reads configuration directly from environment variables in `app/main.py` and `app/db.py`; the package was never imported. This keeps the declared stack identical to the installed and used dependencies, following DEC-006.

## DEC-008 — Security review findings (2026-11-27)

A comprehensive security review was performed covering XSS, CSRF, RBAC, SQL injection, path traversal, and secrets management. **No vulnerabilities found.** Key findings:
- Markdown output is sanitized via `nh3.clean()` with a strict tag allowlist; Jinja2 autoescaping is enabled by default.
- CSRF protection uses `secrets.compare_digest()` on all state-changing API and form endpoints.
- RBAC correctly restricts reader to `public` pages only; editors cannot export or manage users.
- All SQL queries use parameterized placeholders; no f-string SQL detected.
- Page path validation rejects `.`, `..`, absolute paths, and unsafe characters; export uses `PurePosixPath` with re-validation.
- One low-priority note: `SECRET_KEY` defaults to `"dev-secret-change-me"` in `SessionMiddleware`; must be overridden via `SECRET_KEY` env var before production deployment.
