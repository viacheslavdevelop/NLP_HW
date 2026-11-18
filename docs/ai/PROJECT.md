# MiniWiki Project

- Product: private team wiki with Markdown pages and hierarchical paths.
- Stack: Python 3.12, FastAPI, SQLite, Jinja2, MarkdownIt, nh3, Argon2, signed sessions.
- Modules: `app/main.py` application wiring; `db.py` schema; `security.py` session and RBAC; `pages.py` page CRUD; `discovery.py` search, tags, tree, export; `auth.py` API login; `users.py` user API; `ui.py` HTML routes and template context; `templates/` Jinja2 pages; `static/` local CSS and vanilla JS.
- UI: sidebar page tree and tags, admin users page (`/users`), Markdown editor with debounced server-side sanitized preview, responsive neutral layout.
- Roles: admin manages all data, exports and users; editor manages pages; reader sees only `public` pages and public tags.
- Config: `ADMIN_USERNAME`, `ADMIN_PASSWORD` (12+ chars), `SECRET_KEY`, optional `DATABASE_PATH`.
- Run: `docker compose up --build`; docs: `/api/docs`; health: `/health`.
- Checks: `pytest -q`, `ruff check .`; manual Docker check remains required.
