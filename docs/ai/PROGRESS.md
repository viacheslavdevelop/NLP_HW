# Progress

## Meta
- Дата: 2026-11-18
- Спринт: UI polish + управление пользователями
- Сессия: нейтральный интерфейс, Jinja2-шаблоны, предпросмотр Markdown, админ-страница пользователей

## Status
GREEN — MVP реализован, UI обновлён, все проверки зелёные; Docker и отчёт требуют действий человека.

## Сделано
- Реализованы FastAPI-приложение и схема SQLite.
- Добавлены CRUD страниц, роли, CSRF, валидация путей и доступ reader только к `public`.
- Добавлены безопасный Markdown-рендер, вход по сессии, поиск, теги, дерево и ZIP-экспорт.
- Добавлены Dockerfile, Compose, `.env.example`, README, API-документация и пять Project Rules.
- Инициализирован Git; `docs/PLAN.md` и `docs/description.md` игнорируются.
- **Спринт 1: Тесты** — 69 тестов в 11 файлах и `conftest.py`: health, CRUD, XSS, RBAC, CSRF, поиск, теги, дерево, экспорт, bootstrap, harness, UI.
- **Спринт 2: Скрипты** — `check_no_secrets.py`, `smoke_test.sh`.
- **Сессия UI**: inline HTML заменён на Jinja2-шаблоны (`base`, `index`, `page_view`, `page_form`, `search`, `tag`, `users`, `login`, `error`).
- Добавлены нейтральный адаптивный CSS, локальный `app.js`, мобильная навигация и подтверждение опасных действий.
- Добавлен предпросмотр Markdown через `POST /pages/preview` с очисткой `nh3`; редактор и предпросмотр работают в двух панелях.
- Добавлена админ-страница `/users`: создание пользователя, смена роли, включение/отключение, сброс пароля и удаление с серверными ограничениями.
- Добавлены дерево страниц и теги в боковой панели, HTML-страницы тегов, поиск и удаление страниц из интерфейса.
- Закрыт leak: reader больше не видит теги непубличных страниц (`visible_tags`).
- HTML-ошибки 403/404/422 и 401-редирект оформлены шаблоном `error.html`.
- **Проверки**: `pytest -q` 69 passed, `ruff check .` clean, `validate_skills.py` pass, `grep_dangerous.py` clean, `check_no_secrets.py` pass.

## В работе
- Нет.

## Проверки
- `python3 -m compileall -q app`: passed.
- `pytest -q`: 69 passed, 0 failed.
- `ruff check .`: all checks passed.
- `validate_skills.py`: validated 3 skills.
- `grep_dangerous.py`: no dangerous patterns found.
- `check_no_secrets.py`: no secrets detected.
- `check_handoff.py`: context handoff files present.
- Docker: not run; Docker CLI is installed, but the container has not been built or started.

## Next (первые 3 задачи)
1. Спринт 5: отчёт — текст `docs/report/report.md`, диаграммы Mermaid, `build_report.py`.
2. Студент: скриншоты GigaIDE (18 шт), включая UI, Docker и `/api/docs`.
3. Студент: нормоконтроль, подпись и загрузка отчёта.

## Блокеры
- Docker CLI установлен, но `docker compose up --build` ещё не выполнялся; проверка и скриншот — за студентом.
- Скриншоты GigaIDE, нормоконтроль, подпись и загрузка — только студент.

## Изменённые файлы (текущая сессия)
- `app/ui.py` — Jinja2-контекст, HTML-маршруты, предпросмотр, админ-управление пользователями.
- `app/main.py` — HTML/JSON обработчик ошибок, срок cookie 7 дней.
- `app/auth.py` — удалены дублирующие HTML-маршруты `/login`, оставлен API.
- `app/discovery.py` — `visible_tags` и фильтрация тегов для reader.
- `app/templates/*.html` — новый интерфейс.
- `app/static/style.css` — нейтральная адаптивная тема.
- `app/static/app.js` — мобильное меню, подтверждения, предпросмотр.
- `tests/test_ui.py` — 15 тестов UI и управления пользователями.
- `README.md`, `docs/api.md`, `docs/ai/PROJECT.md`, `DECISIONS.md`, `GOTCHAS.md`.

## Заметка для следующей сессии
- UI и админ-управление пользователями готовы. Перед отчётом проверить Docker на машине студента и снять скриншоты; новых зависимостей не добавлялось.
