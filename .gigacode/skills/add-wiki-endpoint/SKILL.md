---
name: add-wiki-endpoint
description: "Добавляет или изменяет API-маршрут MiniWiki по соглашениям проекта; использовать для новых endpoint, CRUD, поиска, тегов и API-документации."
---

# Add Wiki Endpoint

1. Прочитай `.gigacode/rules/` и соответствующий существующий модуль `app/`.
2. Для нового маршрута обнови схему запроса, бизнес-логику, router и `docs/api.md`.
3. Сохраняй параметризованные SQL-запросы, проверку роли и CSRF для изменений.
4. Добавь тесты успешного ответа, ошибок и доступа по ролям.
5. Проверь `pytest -q` и `ruff check .`.

См. [API conventions](references/api-conventions.md).