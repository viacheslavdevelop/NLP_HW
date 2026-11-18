# MiniWiki

Учебная Wiki на FastAPI и SQLite: Markdown с очисткой HTML, роли admin/editor/reader, поиск, теги, дерево страниц и ZIP-экспорт.

## Запуск

1. Скопируйте `.env.example` в `.env` и задайте уникальные ADMIN_PASSWORD (не короче 12 символов) и SECRET_KEY.
2. Выполните `docker compose up --build`.
3. Откройте http://localhost:8000/login; API доступно на http://localhost:8000/api/docs.

Администратор создаётся при первом старте. Существующий аккаунт сохраняется; его роль гарантируется как admin. Данные лежат в Docker volume `miniwiki_data`.

## Интерфейс

После входа доступны дерево страниц и теги в боковой панели, поиск по заголовкам и тексту, создание и редактирование страниц с Markdown-предпросмотром. Администратор открывает раздел «Пользователи» (`/users`): там можно создать нового пользователя, сменить роль, отключить или включить учётную запись, сбросить пароль и удалить пользователя. Reader видит только страницы с тегом `public`.

## Локальная разработка

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest -q
ruff check .
```

Для локального старта задайте те же `ADMIN_USERNAME`, `ADMIN_PASSWORD` и `SECRET_KEY`. По умолчанию база находится в `./miniwiki.db`.

## API

Публичны health check, OpenAPI и страница входа. Перед изменяющим API-запросом получите CSRF-токен через `GET /api/auth/csrf`, затем отправляйте его в `X-CSRF-Token`. Страницы поддерживают CRUD в `/api/pages`; поиск, теги, дерево, экспорт и пользователи доступны в `/api/search`, `/api/tags`, `/api/tree`, `/api/export`, `/api/users`. Reader видит только страницы с тегом `public`; экспорт и управление пользователями доступны admin.

См. [API guide](docs/api.md) и [контекст проекта](docs/ai/PROJECT.md).