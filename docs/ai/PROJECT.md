# MiniWiki Project

- Product: private team wiki with Markdown pages and hierarchical paths.
- Stack: Python 3.12, FastAPI, SQLite, Jinja2, MarkdownIt, nh3, Argon2, signed sessions.
- Modules: `app/main.py` application wiring; `db.py` schema; `security.py` session and RBAC; `pages.py` CRUD; `discovery.py` search, tags, tree, export; `auth.py` login; `markdown_render.py` sanitized Markdown.
- Roles: admin manages all data and exports; editor manages pages; reader sees only `public` pages.
- Config: `ADMIN_USERNAME`, `ADMIN_PASSWORD` (12+ chars), `SECRET_KEY`, optional `DATABASE_PATH`.
- Run: `docker compose up --build`; docs: `/api/docs`; health: `/health`.
- Checks: `pytest -q`, `ruff check .`; manual Docker check remains required.