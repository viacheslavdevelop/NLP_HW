# REST API

OpenAPI UI: `/api/docs`; schema: `/api/openapi.json`.

## Session and CSRF

Call `GET /api/auth/csrf`, retain the session cookie, and send its token in `X-CSRF-Token` on login and every state-changing request. Login uses form fields `username` and `password`. The session cookie is signed, HttpOnly, SameSite=Lax, and Secure in production.

## Routes

| Method | Path | Access |
|---|---|---|
| GET | `/health` | Everyone |
| GET | `/api/auth/csrf` | Everyone |
| POST | `/api/auth/login` | Everyone |
| POST / GET | `/api/auth/logout`, `/api/auth/me` | Authenticated |
| GET / POST | `/api/pages` | Reader+ / Editor+ |
| GET / PUT / DELETE | `/api/pages/{path}` | Reader+ / Editor+ |
| GET | `/api/pages/{path}/tags` | Reader+ |
| GET | `/api/search?q=...` | Reader+ |
| GET | `/api/tags`, `/api/tags/{slug}/pages` | Reader+ |
| GET | `/api/tree` | Reader+ |
| GET | `/api/export` | Admin |
| GET / POST | `/api/users` | Admin |
| PATCH / DELETE | `/api/users/{id}` | Admin |

Reader can access only pages tagged `public`; inaccessible pages return 404. Page paths use safe slash-separated segments. Export is a ZIP containing Markdown files in the same hierarchy.

Status codes: 401 unauthenticated or invalid credentials; 403 forbidden role or CSRF; 404 missing or hidden page; 409 duplicate path; 422 invalid input.

## Web UI routes

| Method | Path | Purpose |
|---|---|---|
| GET / POST | `/login` | Вход (POST с CSRF) |
| POST | `/logout` | Выход (CSRF) |
| GET | `/` | Обзор страниц |
| GET / POST | `/pages/new` | Создание страницы |
| GET | `/pages/{path}` | Просмотр страницы |
| GET / POST | `/edit/{path}` | Редактирование страницы |
| POST | `/delete/{path}` | Удаление страницы (CSRF) |
| POST | `/pages/preview` | Безопасный предпросмотр Markdown |
| GET | `/search?q=...` | Поиск в интерфейсе |
| GET | `/tags/{slug}` | Страницы тега |
| GET / POST | `/users` | Список и создание пользователей (admin) |
| POST | `/users/{id}/role`, `/users/{id}/active`, `/users/{id}/password`, `/users/{id}/delete` | Управление пользователем (admin) |
| GET | `/export` | Переадресация на ZIP-экспорт (admin) |

HTML-формы используют поле `csrf_token`; API — заголовок `X-CSRF-Token`. `reader` не видит непубличные страницы, теги и элементы дерева.
