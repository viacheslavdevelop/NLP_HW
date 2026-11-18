# Источники отчёта

Документ является единственным реестром библиографических записей. `build_report.py` берёт отсюда описания, проверяет, что каждый источник процитирован в `report.md`, и присваивает номера в порядке итогового списка. `check_report.py` проверяет уникальность ключей, наличие URL и даты обращения для электронных ресурсов, диапазон ссылок `[n]` и отсутствие нецитируемых источников.

## Правила

1. В список включаются только источники, на которые есть ссылки в тексте.
2. Русские источники идут первыми, затем иностранные, внутри группы – по алфавиту.
3. Номер в списке пишется без точки и скобки: `1 `.
4. Запись заканчивается точкой.
5. Электронный ресурс оформляется так: `Название : сайт. – URL: адрес (дата обращения: ДД.ММ.ГГГГ).`
6. Дата обращения – фактическая дата проверки, 18.11.2026.
7. URL проверены 18.11.2026; все перечисленные адреса вернули HTTP 200.
8. Не допускается добавлять источник только ради количества.

## Реестр

| key | description | url | accessed | sections |
|---|---|---|---|---|
| gost327 | ГОСТ 7.32-2017. Отчет о научно-исследовательской работе. Структура и правила оформления. – Москва : Стандартинформ, 2017. – 32 с. | https://docs.cntd.ru/document/1200157208 | 18.11.2026 | ВВЕДЕНИЕ |
| gost7100 | ГОСТ Р 7.0.100-2018. Библиографическая запись. Библиографическое описание. Общие требования и правила составления. – Москва : Стандартинформ, 2018. – 124 с. | https://docs.cntd.ru/document/1200161674 | 18.11.2026 | ВВЕДЕНИЕ |
| skills | Agent Skills Specification : сайт. – URL: https://agentskills.io/specification (дата обращения: 18.11.2026). | https://agentskills.io/specification | 18.11.2026 | 1.1, 3.1, 3.2 |
| argon2 | argon2-cffi Documentation : сайт. – URL: https://argon2-cffi.readthedocs.io/ (дата обращения: 18.11.2026). | https://argon2-cffi.readthedocs.io/ | 18.11.2026 | 1.3, 4.3 |
| docker | Docker Compose Documentation : сайт. – URL: https://docs.docker.com/compose/ (дата обращения: 18.11.2026). | https://docs.docker.com/compose/ | 18.11.2026 | 1.3, 4.5 |
| fastapi | FastAPI Documentation : сайт. – URL: https://fastapi.tiangolo.com/ (дата обращения: 18.11.2026). | https://fastapi.tiangolo.com/ | 18.11.2026 | 1.3, 1.4, 4.2, 4.5 |
| gigaide | GigaIDE : среда разработки. – URL: https://gitverse.ru/features/gigaide/desktop/download/ (дата обращения: 18.11.2026). | https://gitverse.ru/features/gigaide/desktop/download/ | 18.11.2026 | 1.1, 1.2, 2.1, 3.2 |
| jinja | Jinja Documentation : сайт. – URL: https://jinja.palletsprojects.com/ (дата обращения: 18.11.2026). | https://jinja.palletsprojects.com/ | 18.11.2026 | 1.3, 1.4 |
| markdownit | markdown-it-py Documentation : сайт. – URL: https://markdown-it-py.readthedocs.io/ (дата обращения: 18.11.2026). | https://markdown-it-py.readthedocs.io/ | 18.11.2026 | 1.3, 4.4 |
| nh3 | nh3 Documentation : сайт. – URL: https://nh3.readthedocs.io/ (дата обращения: 18.11.2026). | https://nh3.readthedocs.io/ | 18.11.2026 | 1.3, 4.3 |
| pytest | pytest Documentation : сайт. – URL: https://docs.pytest.org/ (дата обращения: 18.11.2026). | https://docs.pytest.org/ | 18.11.2026 | 1.3, 4.5 |
| python | Python 3.12 Documentation : сайт. – URL: https://docs.python.org/3.12/ (дата обращения: 18.11.2026). | https://docs.python.org/3.12/ | 18.11.2026 | 1.3 |
| sqlite | SQLite Documentation : сайт. – URL: https://www.sqlite.org/docs.html (дата обращения: 18.11.2026). | https://www.sqlite.org/docs.html | 18.11.2026 | 1.3, 4.2 |
| wikijs | Wiki.js Documentation : сайт. – URL: https://docs.requarks.io/ (дата обращения: 18.11.2026). | https://docs.requarks.io/ | 18.11.2026 | 1.1, 4.1 |

## Итоговый список

Ниже приведён порядок, который должен получить `build_report.py`. Номера в тексте отчёта ставятся только через `[[REF:key]]`.

1. ГОСТ 7.32-2017. Отчет о научно-исследовательской работе. Структура и правила оформления. – Москва : Стандартинформ, 2017. – 32 с.
2. ГОСТ Р 7.0.100-2018. Библиографическая запись. Библиографическое описание. Общие требования и правила составления. – Москва : Стандартинформ, 2018. – 124 с.
3. Agent Skills Specification : сайт. – URL: https://agentskills.io/specification (дата обращения: 18.11.2026).
4. argon2-cffi Documentation : сайт. – URL: https://argon2-cffi.readthedocs.io/ (дата обращения: 18.11.2026).
5. Docker Compose Documentation : сайт. – URL: https://docs.docker.com/compose/ (дата обращения: 18.11.2026).
6. FastAPI Documentation : сайт. – URL: https://fastapi.tiangolo.com/ (дата обращения: 18.11.2026).
7. GigaIDE : среда разработки. – URL: https://gitverse.ru/features/gigaide/desktop/download/ (дата обращения: 18.11.2026).
8. Jinja Documentation : сайт. – URL: https://jinja.palletsprojects.com/ (дата обращения: 18.11.2026).
9. markdown-it-py Documentation : сайт. – URL: https://markdown-it-py.readthedocs.io/ (дата обращения: 18.11.2026).
10. nh3 Documentation : сайт. – URL: https://nh3.readthedocs.io/ (дата обращения: 18.11.2026).
11. pytest Documentation : сайт. – URL: https://docs.pytest.org/ (дата обращения: 18.11.2026).
12. Python 3.12 Documentation : сайт. – URL: https://docs.python.org/3.12/ (дата обращения: 18.11.2026).
13. SQLite Documentation : сайт. – URL: https://www.sqlite.org/docs.html (дата обращения: 18.11.2026).
14. Wiki.js Documentation : сайт. – URL: https://docs.requarks.io/ (дата обращения: 18.11.2026).

## Карта цитирования

| Раздел | Источники | Назначение ссылки |
|---|---|---|
| ВВЕДЕНИЕ | 1, 2 | Соответствие отчёта ГОСТ 7.32-2017 и оформление библиографии по ГОСТ Р 7.0.100-2018 |
| 1.1 | 3, 7, 14 | Понятие агентской обвязки, навыков, GigaIDE и назначение Wiki.js |
| 1.2 | 7 | Архитектура обвязки и режимы GigaIDE |
| 1.3 | 4, 5, 6, 8, 9, 10, 11, 12, 13 | Обоснование выбора технологий |
| 1.4 | 6, 8 | Компоненты MiniWiki и серверный рендеринг |
| 2.1 | 7 | Хранение правил в GigaIDE |
| 3.1 | 3 | Формат `SKILL.md` и ограничения |
| 3.2 | 3, 7 | Реализованные навыки и их отображение в GigaIDE |
| 4.1 | 14 | Сопоставление с Wiki.js |
| 4.2 | 6, 13 | Маршруты FastAPI и хранение в SQLite |
| 4.3 | 4, 10 | Argon2id и очистка HTML |
| 4.4 | 9 | Рендеринг Markdown |
| 4.5 | 5, 6, 11 | Тестирование и контейнерный запуск |

## Проверка URL

| URL | Код | Дата |
|---|---|---|
| https://docs.cntd.ru/document/1200157208 | 200 | 18.11.2026 |
| https://docs.cntd.ru/document/1200161674 | 200 | 18.11.2026 |
| https://agentskills.io/specification | 200 | 18.11.2026 |
| https://argon2-cffi.readthedocs.io/ | 200 | 18.11.2026 |
| https://docs.docker.com/compose/ | 200 | 18.11.2026 |
| https://fastapi.tiangolo.com/ | 200 | 18.11.2026 |
| https://gitverse.ru/features/gigaide/desktop/download/ | 200 | 18.11.2026 |
| https://jinja.palletsprojects.com/ | 200 | 18.11.2026 |
| https://markdown-it-py.readthedocs.io/ | 200 | 18.11.2026 |
| https://nh3.readthedocs.io/ | 200 | 18.11.2026 |
| https://docs.pytest.org/ | 200 | 18.11.2026 |
| https://docs.python.org/3.12/ | 200 | 18.11.2026 |
| https://www.sqlite.org/docs.html | 200 | 18.11.2026 |
| https://docs.requarks.io/ | 200 | 18.11.2026 |

## Проблема доли электронных ресурсов

Из 14 источников 12 описаны как электронные ресурсы с URL, что составляет около 86 % списка. Методические материалы рекомендуют, чтобы электронные ресурсы составляли не более примерно 1/3 списка. Полностью проверенных печатных источников, которые действительно использовались при выполнении работы, недостаточно.

Варианты решения:

1. Согласовать с нормоконтролем, что официальная документация технологий и стандарты в электронном виде не считаются «произвольными интернет-источниками».
2. Добавить 3–5 реально использованных печатных учебных изданий по Python, базам данных и веб-разработке, указав их в тексте.
3. Сократить список до источников, которые действительно цитируются, и согласовать фактическую долю URL.

До решения вопрос Q-20 остаётся открытым. Выдумывать печатные издания и страницы нельзя.

## Исключённые источники

| Источник | Причина исключения |
|---|---|
| `docs/PLAN.md` | Устаревший внутренний документ, содержит неверные сведения о SQLAlchemy, HTMX и числе тестов |
| `docs/description.md` | Внутреннее задание, не является публикуемым источником |
| Статьи и блоги без автора и даты | Не проверены, не используются |
| Учебники, которые не открывались | Нельзя подтвердить факт использования |

## Журнал изменений

| Дата | Изменение |
|---|---|
| 2026-11-18 | Создан реестр, проверены 14 URL, зафиксирована проблема доли электронных ресурсов |
