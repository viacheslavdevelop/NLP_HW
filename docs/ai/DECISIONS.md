# Decisions

## DEC-001 — SQLite and direct SQL

Use SQLite with parameterized `sqlite3` statements for the MVP to keep deployment self-contained. The plan preferred SQLAlchemy; this deviation avoids adding an ORM layer and should be reviewed before final submission.

## DEC-002 — Signed cookie sessions

Use Starlette's signed session cookie with server-side role lookup on each request. State-changing endpoints require a CSRF token.

## DEC-003 — Synchronous API handlers

Use synchronous FastAPI handlers around the synchronous SQLite driver.

## DEC-004 — Local static assets

Keep frontend assets local; do not depend on CDNs or a Node build.