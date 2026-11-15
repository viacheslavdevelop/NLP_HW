# Progress

## Status
GREEN — all MVP features implemented, tests passing, lint clean.

## Done
- Created FastAPI application wiring and SQLite schema.
- Added page CRUD with role checks, CSRF protection, path validation and public-only reader visibility.
- Added sanitized Markdown rendering, session login, search, tags, tree and ZIP export routes.
- Added Dockerfile, Compose configuration, environment example, README, API guide and five Project Rules.
- Initialized Git; `docs/PLAN.md` and `docs/description.md` are ignored.
- **Спринт 1: Тесты** — 53 теста в 10 файлах: health, CRUD, XSS, RBAC, CSRF, поиск, теги, дерево, экспорт, bootstrap, harness.
- **Спринт 2: Скрипты** — `check_no_secrets.py`, `smoke_test.sh`.
- **Проверки**: `pytest -q` 53 passed, `ruff check .` clean, `validate_skills.py` pass, `grep_dangerous.py` clean, `check_handoff.py` pass.

## Checks
- `python3 -m compileall -q app`: passed.
- `pytest -q`: 53 passed, 0 failed.
- `ruff check .`: all checks passed.
- `validate_skills.py`: validated 3 skills.
- `grep_dangerous.py`: no dangerous patterns found.
- `check_handoff.py`: context handoff files present.
- Docker: not run (requires Docker Desktop/Colima).

## Next
1. Спринт 4: Отчёт — текст report.md, диаграммы Mermaid, build_report.py.
2. Студент: скриншоты GigaIDE (18 шт), нормоконтроль, подпись, загрузка.

## Blockers
- Docker не установлен локально; финальная проверка `docker compose up --build` — студент.
- Скриншоты GigaIDE, нормоконтроль, подпись и загрузка — только студент.

## Изменённые файлы
- `tests/conftest.py` — фикстуры: client, admin_token, editor_token, reader_token
- `tests/test_health.py` — health check
- `tests/test_pages.py` — CRUD, unique, 404, 409, path validation
- `tests/test_markdown_xss.py` — 7 XSS payload-тестов + safe markdown
- `tests/test_auth_rbac.py` — login, logout, CSRF, 3 роли, reader public-only
- `tests/test_search_tags_tree.py` — поиск, casefold русский, теги, дерево
- `tests/test_export.py` — ZIP структура, frontmatter, admin-only, path traversal
- `tests/test_admin_bootstrap.py` — bootstrap admin
- `tests/test_api_docs.py` — /api/docs, OpenAPI schema
- `tests/test_harness.py` — rules/skills валидация
- `scripts/check_no_secrets.py` — сканирование на секреты
- `scripts/smoke_test.sh` — Docker smoke test
- `docs/ai/PROGRESS.md` — обновление статуса