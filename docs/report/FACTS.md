# Реестр проверенных фактов

Документ содержит только сведения, подтверждённые файлами репозитория, выполненными командами или официальными страницами. Каждый факт имеет идентификатор, источник и дату проверки. Если факт не подтверждён, он попадает в раздел «Запрещённые утверждения» и не используется в отчёте.

Дата проверки: 2026-11-18. Коммит: `dcdcccd`.

## 1. Проект и назначение

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-001 | MiniWiki – упрощённый аналог Wiki.js для демонстрации агентской обвязки | `README.md`, `docs/description.md` | подтверждено |
| F-002 | Проект реализует вики-страницы с иерархическими путями, тегами, поиском, ролями и экспортом | `README.md`, `app/`, `tests/` | подтверждено |
| F-003 | Репозиторий содержит три коммита: `3f07ec2` (feat: working lab), `3454ebe` (style: fancy gui), `dcdcccd` (docs: report plan) | `git log`, `evidence/git-log.txt` | подтверждено |
| F-004 | Рабочая ветка – `main`, HEAD – `dcdcccd` | `git status`, `git log` | подтверждено |

## 2. Технологический стек

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-010 | Python 3.12 | `pyproject.toml`, `Dockerfile`, окружение `.venv` | подтверждено |
| F-011 | FastAPI – веб-фреймворк | `requirements.txt`, `app/main.py` | подтверждено |
| F-012 | SQLite используется через стандартный модуль `sqlite3`, без ORM | `app/db.py`, `app/*.py` | подтверждено |
| F-013 | Jinja2 – шаблонизатор | `requirements.txt`, `app/templates/` | подтверждено |
| F-014 | markdown-it-py преобразует Markdown в HTML | `app/markdown_render.py` | подтверждено |
| F-015 | nh3 очищает HTML по белому списку | `app/markdown_render.py` | подтверждено |
| F-016 | argon2-cffi хранит пароли в формате Argon2id | `app/security.py` | подтверждено |
| F-017 | itsdangerous используется косвенно через `SessionMiddleware` Starlette | `app/main.py`, `requirements.txt` | подтверждено |
| F-018 | pydantic-settings удалён из `requirements.txt` решением DEC-007; код читает настройки из переменных окружения | `requirements.txt`, `app/main.py`, `docs/ai/DECISIONS.md` | подтверждено |
| F-019 | Docker Compose и Dockerfile описывают запуск в контейнере | `docker-compose.yml`, `Dockerfile` | подтверждено (только файлы) |
| F-020 | pytest – тестовый фреймворк | `requirements-dev.txt`, `pyproject.toml`, `tests/` | подтверждено |
| F-021 | ruff – линтер и форматтер | `requirements-dev.txt`, `pyproject.toml`, `evidence/ruff.txt` | подтверждено |
| F-022 | SQLAlchemy удалён из `requirements.txt` решением DEC-006; код использует stdlib `sqlite3` | `requirements.txt`, `docs/ai/DECISIONS.md` | подтверждено |
| F-023 | Приложение не использует HTMX и React | `app/templates/`, `app/static/` | подтверждено |

## 3. Количественные показатели

| ID | Факт | Значение | Источник | Статус |
|---|---|---|---|---|
| F-030 | Модули приложения | 10 файлов в `app/` | `app/` | подтверждено |
| F-031 | Шаблоны | 10 файлов в `app/templates/` | `app/templates/` | подтверждено |
| F-032 | Тестовые модули | 11 файлов плюс `conftest.py` | `tests/` | подтверждено |
| F-033 | Пройденные тесты | 69 passed, 1 warning | `evidence/pytest.txt` | подтверждено |
| F-034 | Замечания ruff | 0, `All checks passed!` | `evidence/ruff.txt` | подтверждено |
| F-035 | Project Rules | 5 файлов | `.gigacode/rules/` | подтверждено |
| F-036 | Навыки | 3 каталога | `.gigacode/skills/` | подтверждено |
| F-037 | Валидация навыков | `Validated 3 skills.` | `evidence/validate-skills.txt` | подтверждено |
| F-038 | Контекстные документы | 4 файла | `docs/ai/` | подтверждено |
| F-039 | Коммиты | 3 | `evidence/git-log.txt` | подтверждено |
| F-040 | Скриншоты | 0 на дату проверки | `assets/screenshots/` | подтверждено |
| F-041 | PDF | отсутствует | `build/` | подтверждено |

Предупреждение pytest: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead`, источник `.venv/lib/python3.12/site-packages/fastapi/testclient.py:1`. Предупреждение не является ошибкой тестов и должно быть указано в отчёте как известное ограничение.

## 4. Структура приложения

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-050 | `app/main.py` создаёт FastAPI с title «MiniWiki API», version 1.0.0, docs `/api/docs`, openapi `/api/openapi.json` | `app/main.py` | подтверждено |
| F-051 | Lifespan вызывает `init_db()` и `bootstrap_admin()` | `app/main.py` | подтверждено |
| F-052 | `SessionMiddleware` использует `SECRET_KEY`, cookie `miniwiki_session`, `max_age` 7 дней, `same_site="lax"`, `https_only` при `ENVIRONMENT=production` | `app/main.py` | подтверждено |
| F-053 | Статика подключена по `/static` | `app/main.py` | подтверждено |
| F-054 | Роутеры `pages`, `auth`, `discovery`, `ui`, `users` подключены в `main.py` | `app/main.py` | подтверждено |
| F-055 | Обработчик ошибок возвращает JSON для API и `/health`, редирект на `/login` при 401, HTML-страницу для остальных случаев | `app/main.py` | подтверждено |
| F-056 | `GET /health` возвращает `{"status": "ok"}` | `app/main.py`, `evidence` | подтверждено кодом |
| F-057 | `app/db.py` определяет путь к БД из `DATABASE_PATH` или `DATABASE_URL`, удаляя префикс `sqlite:///` | `app/db.py` | подтверждено |
| F-058 | `connect()` включает `PRAGMA foreign_keys=ON` и `row_factory=sqlite3.Row` | `app/db.py` | подтверждено |
| F-059 | `init_db()` создаёт таблицы `users`, `pages`, `tags`, `page_tags`, добавляет `search_text` при миграции и индекс `ix_pages_path` | `app/db.py` | подтверждено |
| F-060 | `security.py` использует `PasswordHasher` из argon2-cffi | `app/security.py` | подтверждено |
| F-061 | `current_user()` читает `request.session["uid"]` | `app/security.py` | подтверждено |
| F-062 | `require_user(roles=...)` возвращает 401 без пользователя и 403 при недостаточной роли | `app/security.py` | подтверждено |
| F-063 | `check_csrf()` принимает токен из заголовка `x-csrf-token` или поля `csrf_token`, сравнивает через `compare_digest`, возвращает 403 при несовпадении | `app/security.py` | подтверждено |
| F-064 | `bootstrap_admin()` требует `ADMIN_PASSWORD` не короче 12 символов, создаёт или повышает администратора | `app/security.py` | подтверждено |
| F-065 | `checked_path()` допускает сегменты из `\w.-`, длину до 500 символов, запрещает `.` и `..`, возвращает 422 | `app/pages.py` | подтверждено |
| F-066 | `get_tags()` и `set_tags()` нормализуют slug тегов | `app/pages.py` | подтверждено |
| F-067 | `GET /api/pages` фильтрует результаты для роли reader по публичным страницам | `app/pages.py` | подтверждено |
| F-068 | `POST /api/pages` требует роль editor или admin, CSRF и возвращает 409 при конфликте пути | `app/pages.py` | подтверждено |
| F-069 | `GET /api/pages/{path}` возвращает 404 для reader при непубличной странице и HTML, очищенный nh3 | `app/pages.py` | подтверждено |
| F-070 | `PUT` и `DELETE` страницы реализованы, `DELETE` возвращает 204 | `app/pages.py` | подтверждено |
| F-071 | `visible_tags()` скрывает от reader теги, у которых нет публичных страниц | `app/discovery.py` | подтверждено |
| F-072 | `GET /api/search` использует `list_pages()` и поиск по `search_text` | `app/discovery.py` | подтверждено |
| F-073 | `GET /api/tree` строит вложенную структуру по сегментам пути с ключом `_path` | `app/discovery.py` | подтверждено |
| F-074 | `GET /api/export` доступен только admin и отдаёт ZIP с Markdown-файлами и YAML front matter | `app/discovery.py` | подтверждено |
| F-075 | `app/auth.py` реализует `/api/auth/csrf`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me` | `app/auth.py` | подтверждено |
| F-076 | `app/users.py` реализует CRUD пользователей с ограничениями pydantic и защитой последнего администратора | `app/users.py` | подтверждено |
| F-077 | `app/markdown_render.py` включает HTML в MarkdownIt и очищает результат nh3 по белому списку | `app/markdown_render.py` | подтверждено |
| F-078 | `app/ui.py` содержит HTML-маршруты главной, входа, поиска, тегов, пользователей, создания, просмотра, редактирования, удаления, предпросмотра и экспорта | `app/ui.py` | подтверждено |

## 5. Модель данных

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-080 | Таблица `users`: `id`, `username` UNIQUE, `password_hash`, `role` с CHECK `admin/editor/reader`, `is_active` | `app/db.py` | подтверждено |
| F-081 | Таблица `pages`: `id`, `path` UNIQUE, `title`, `body_md`, `search_text`, `updated_at` | `app/db.py` | подтверждено |
| F-082 | Таблица `tags`: `id`, `slug` UNIQUE, `name` | `app/db.py` | подтверждено |
| F-083 | Таблица `page_tags`: `page_id`, `tag_id`, составной первичный ключ, каскадное удаление | `app/db.py` | подтверждено |
| F-084 | Включены внешние ключи SQLite | `app/db.py` | подтверждено |
| F-085 | Индекс `ix_pages_path` ускоряет поиск по пути | `app/db.py` | подтверждено |

## 6. API

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-090 | `GET /health` | `app/main.py` | подтверждено |
| F-091 | `GET /api/auth/csrf`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | `app/auth.py` | подтверждено |
| F-092 | `GET /api/pages`, `POST /api/pages` | `app/pages.py` | подтверждено |
| F-093 | `GET /api/pages/{path}`, `PUT /api/pages/{path}`, `DELETE /api/pages/{path}` | `app/pages.py` | подтверждено |
| F-094 | `GET /api/search?q=` | `app/discovery.py` | подтверждено |
| F-095 | `GET /api/tags`, `GET /api/tags/{slug}/pages` | `app/discovery.py` | подтверждено |
| F-096 | `GET /api/tree` | `app/discovery.py` | подтверждено |
| F-097 | `GET /api/export` только для admin | `app/discovery.py` | подтверждено |
| F-098 | `GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}`, `DELETE /api/users/{id}` | `app/users.py` | подтверждено |
| F-099 | HTML-маршруты: `/login`, `/logout`, `/`, `/pages/new`, `/pages/{path}`, `/edit/{path}`, `/delete/{path}`, `/pages/preview`, `/search`, `/tags/{slug}`, `/users`, `/export` | `app/ui.py` | подтверждено |
| F-100 | Коды ошибок 401, 403, 404, 409, 422 используются и описаны в `docs/api.md` | `docs/api.md`, код | подтверждено |
| F-101 | CSRF-токен передаётся полем `csrf_token` или заголовком `x-csrf-token` | `docs/api.md`, `app/security.py` | подтверждено |

## 7. Безопасность

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-110 | Пароли хешируются Argon2id | `app/security.py` | подтверждено |
| F-111 | Сессия хранится в подписанной cookie, `SameSite=Lax` | `app/main.py` | подтверждено |
| F-112 | В production cookie помечается `https_only` | `app/main.py` | подтверждено |
| F-113 | CSRF-токен сравнивается через `compare_digest` | `app/security.py` | подтверждено |
| F-114 | HTML очищается nh3, разрешены только безопасные теги и схемы `http`, `https`, `mailto` | `app/markdown_render.py` | подтверждено |
| F-115 | SQL-запросы параметризованы | `app/db.py`, `app/pages.py`, `app/users.py` | подтверждено |
| F-116 | Пути страниц валидируются, обход каталогов запрещён | `app/pages.py` | подтверждено |
| F-117 | Роль reader видит только публичные страницы и получает 404 на скрытые | `app/pages.py`, `tests/test_auth_rbac.py` | подтверждено |
| F-118 | Роль reader не видит теги, связанные только с непубличными страницами | `app/discovery.py`, `tests/test_search_tags_tree.py` | подтверждено |
| F-119 | Секреты читаются из переменных окружения, `.env` исключён из git | `app/main.py`, `.gitignore`, `.env.example` | подтверждено |
| F-120 | Скрипт `check_no_secrets.py` не нашёл секретов | `evidence/no-secrets.txt` | подтверждено |
| F-121 | Скрипт `grep_dangerous.py` не нашёл опасных конструкций | `evidence/grep-dangerous.txt` | подтверждено |
| F-122 | Проверка безопасности не гарантирует отсутствие всех уязвимостей | методическая осторожность | подтверждено как ограничение |

## 8. Агентская обвязка

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-130 | Правило `stack.md` фиксирует Python 3.12, FastAPI, SQLite, Jinja2, локальные ресурсы, границы модулей и запрет CDN | `.gigacode/rules/stack.md` | подтверждено |
| F-131 | Правило `security.md` требует Argon2id, nh3, параметризованный SQL, секреты из окружения, CSRF и серверные проверки прав | `.gigacode/rules/security.md` | подтверждено |
| F-132 | Правило `workflow.md` требует читать контекст, обновлять `PROGRESS.md`, запускать pytest и ruff | `.gigacode/rules/workflow.md` | подтверждено |
| F-133 | Правило `definition-of-done.md` требует тесты, безопасность, документацию и проверки | `.gigacode/rules/definition-of-done.md` | подтверждено |
| F-134 | Правило `context-memory.md` описывает четыре контекстных файла и порядок их чтения | `.gigacode/rules/context-memory.md` | подтверждено |
| F-135 | Навык `add-wiki-endpoint` содержит `SKILL.md` и `references/api-conventions.md`, пять шагов | `.gigacode/skills/add-wiki-endpoint/` | подтверждено |
| F-136 | Навык `security-review` содержит чек-лист и скрипт `grep_dangerous.py`, пять шагов | `.gigacode/skills/security-review/` | подтверждено |
| F-137 | Навык `session-handoff` содержит шаблон прогресса и скрипт `check_handoff.py`, пять шагов | `.gigacode/skills/session-handoff/` | подтверждено |
| F-138 | Валидатор требует минимум три навыка, YAML front matter, совпадение имени с каталогом, длину имени до 64 символов, описание до 1024 символов, тело до 500 строк | `scripts/validate_skills.py` | подтверждено |
| F-139 | `docs/ai/PROJECT.md` содержит 10 строк, `PROGRESS.md` – 62 строки, `DECISIONS.md` – DEC-001…DEC-005, `GOTCHAS.md` – GOTCHA-001…GOTCHA-003 | `docs/ai/` | подтверждено |
| F-140 | В `PROGRESS.md` указан статус GREEN и 69 passed | `docs/ai/PROGRESS.md` | подтверждено |
| F-141 | В истории `PROGRESS.md` встречается устаревшее «53 теста в 10 файлах» | `docs/ai/PROGRESS.md` | подтверждено, требует исправления |
| F-142 | `GOTCHAS.md` не содержит записи о скрытии тегов непубличных страниц, хотя исправление подтверждено кодом и тестом | `docs/ai/GOTCHAS.md`, `app/discovery.py` | подтверждено, требует дополнения |

## 9. Тесты и проверки

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-150 | `evidence/pytest.txt` содержит дату `2026-11-18 10:46:16 +06`, коммит `dcdcccd`, результат `69 passed, 1 warning in 4.34s` | `evidence/pytest.txt` | подтверждено |
| F-151 | `compileall` завершился с кодом 0 | `evidence/compileall.txt` | подтверждено |
| F-152 | `ruff check .` вернул `All checks passed!` | `evidence/ruff.txt` | подтверждено |
| F-153 | Валидатор навыков вернул `Validated 3 skills.` | `evidence/validate-skills.txt` | подтверждено |
| F-154 | `check_no_secrets.py` вернул `No secrets detected.` | `evidence/no-secrets.txt` | подтверждено |
| F-155 | `check_handoff.py` подтвердил наличие обязательных разделов контекста | `evidence/handoff.txt` | подтверждено |
| F-156 | Тестовые модули: `test_admin_bootstrap`, `test_api_docs`, `test_app`, `test_auth_rbac`, `test_export`, `test_harness`, `test_health`, `test_markdown_xss`, `test_pages`, `test_search_tags_tree`, `test_ui` | `tests/` | подтверждено |
| F-157 | `conftest.py` содержит 85 строк и общие фикстуры | `tests/conftest.py` | подтверждено |

## 10. Запуск и окружение

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-160 | `docker-compose.yml` описывает сервис `miniwiki`, порт 8000, том `miniwiki_data`, переменные `ADMIN_PASSWORD` и `SECRET_KEY` как обязательные | `docker-compose.yml` | подтверждено (файл) |
| F-161 | `Dockerfile` основан на `python:3.12-slim`, создаёт пользователя `appuser`, каталог `/data`, HEALTHCHECK на `/health` | `Dockerfile` | подтверждено (файл) |
| F-162 | README описывает запуск `docker compose up --build`, адрес `http://localhost:8000/login`, `/api/docs`, локальный запуск uvicorn, `pytest -q`, `ruff check .` | `README.md` | подтверждено (инструкция) |
| F-163 | Docker установлен в системе по пути `/usr/local/bin/docker` | `which docker` | подтверждено |
| F-164 | На дату проверки контейнер не запускался, скриншот Docker отсутствует | `assets/screenshots/`, журнал команд | не подтверждено |
| F-165 | Microsoft Word и LibreOffice в системе отсутствуют | `which soffice`, `/Applications` | подтверждено |
| F-166 | Шрифты Liberation Serif и DejaVu Sans установлены в `~/Library/Fonts` | `ls ~/Library/Fonts` | подтверждено |
| F-167 | Python в `.venv` – 3.12.10, пакеты python-docx, PyYAML, pypdf установлены | `.venv/bin/python --version`, импорт | подтверждено |

## 11. Титульный лист и методические материалы

| ID | Факт | Источник | Статус |
|---|---|---|---|
| F-170 | Шаблон титула содержит одну секцию, поля 1,83 / 1,5 / 2,0 / 2,0 см, страницу 21,0 × 29,7 см | `templates/title.docx` | подтверждено |
| F-171 | Верхний колонтитул содержит шапку вуза, факультет и кафедру | `templates/title.docx` | подтверждено |
| F-172 | Нижний колонтитул содержит «Омск 2026» | `templates/title.docx` | подтверждено |
| F-173 | Таблица 0 (4 × 2) содержит «ДОМАШНЕЕ ЗАДАНИЕ», дисциплину и тему | `templates/title.docx` | подтверждено |
| F-174 | Таблица 1 (14 × 7) содержит студента, курс, группу, направление, руководителя, подписи и баллы | `templates/title.docx` | подтверждено |
| F-175 | В шаблоне остались «Иванова Ивана Ивановича», «ФИТ-241» и подсказки | `templates/title.docx` | подтверждено, требует замены |
| F-176 | Методические правила подтверждают Liberation Serif 14 пт, интервал 1,5, отступ 1,25 см, поля 3/1,5/2/2 | `docs/examples/Правила оформления отчетов и ПЗ.docx` | подтверждено |
| F-177 | Правила запрещают длинное тире и прямые кавычки, требуют короткое тире и « » | там же | подтверждено |
| F-178 | Правила требуют подписи рисунков снизу и таблиц сверху слева | там же | подтверждено |
| F-179 | Правила требуют код DejaVu Sans 11 пт с одинарным интервалом | там же | подтверждено |
| F-180 | ГОСТ Р 7.0.100-2018 регулирует библиографические записи | `docs/examples/Для студентов ГОСТ 7.0.100-2018.docx` | подтверждено |
| F-181 | ГОСТ 7.32-2017 регулирует структуру и правила оформления отчёта | официальный текст стандарта | подтверждено |
| F-182 | Правила не описывают явно положение номера страницы; принято допущение «внизу по центру» | анализ правил | требует проверки |

## 12. Запрещённые утверждения

Следующие утверждения нельзя использовать без нового доказательства:

- «Docker-контейнер успешно собран и запущен» – нет журнала и скриншота;
- «Приложение открыто в браузере и проверено вручную» – нет скриншотов;
- «Навыки вызваны агентом» – нет скриншотов вызовов;
- «Контекст восстановлен в новой сессии» – нет скриншота;
- «Тестами покрыт весь код» – покрытие не измерялось;
- «Приложение полностью безопасно» – проверки не гарантируют отсутствие уязвимостей;
- «Отчёт прошёл нормоконтроль» – нормоконтроль не выполнялся;
- «Работа сдана» – факт загрузки не подтверждён;
- «Все 18 скриншотов готовы» – каталог пуст;
- «PDF собран» – файл отсутствует;
- «Используется SQLAlchemy» – зависимость удалена, код работает через stdlib `sqlite3`;
- «Поиск работает через FTS» – реализован `LIKE` по `search_text`;
- «В проекте 53 теста» – устаревшая запись, фактически 69.

## 13. Команды воспроизведения

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m compileall -q app tests
.venv/bin/python -m ruff check .
.venv/bin/python scripts/validate_skills.py
.venv/bin/python .gigacode/skills/security-review/scripts/grep_dangerous.py
.venv/bin/python scripts/check_no_secrets.py
.venv/bin/python .gigacode/skills/session-handoff/scripts/check_handoff.py
```

Результаты этих команд на 2026-11-18 сохранены в `docs/report/evidence/`.
