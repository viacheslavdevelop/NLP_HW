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
