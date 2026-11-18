# Отчёт по проекту MiniWiki

Каталог содержит исходники, ресурсы и инструменты сборки отчёта. Единственный источник текста – `report.md`. Оригиналы методических материалов в `docs/examples/` не изменяются.

## Состав каталога

| Путь | Назначение |
|---|---|
| `README.md` | инструкция по работе с отчётом |
| `FORMATTING_SPEC.md` | спецификация оформления и реестр допущений |
| `FACTS.md` | проверенные факты с источниками и статусами |
| `SOURCES.md` | реестр библиографических записей и карта цитирования |
| `OPEN_QUESTIONS.md` | вопросы, блокирующие gates |
| `CONTENT_MAP.md` | структура отчёта, бюджеты и привязка к фактам |
| `report.md` | текст отчёта в разметке сборщика |
| `report_meta.json` | данные титульного листа и счётчики |
| `build_report.py` | сборка DOCX |
| `check_report.py` | проверка DOCX и PDF |
| `requirements-report.txt` | зависимости сборки |
| `templates/title.docx` | копия титульного листа |
| `diagrams/` | Mermaid-исходники и PNG-диаграммы |
| `assets/screenshots/` | скриншоты по реестру |
| `evidence/` | журналы проверок |
| `build/` | итоговые DOCX и PDF |
| `qa_report.md` | отчёт автопроверки |

## Текущий статус

| Gate | Статус | Что осталось |
|---|---|---|
| G0 | не закрыт | Docker и скриншоты отложены студентом; остальные данные подтверждены |
| G1 | в работе | три диаграммы готовы, скриншоты отсутствуют |
| G2 | выполнен в черновике | текст написан, объёмы проверены; раздел 1 длиннее плана на 3 страницы |
| G3 | в работе | черновая сборка без ошибок; нужны скриншоты и обновление TOC в Word |
| G4 | не начат | визуальная проверка, подпись, загрузка |
| G5 | не начат | обновление контекста и коммит |

Факты на 2026-11-18: 69 тестов пройдено, 1 предупреждение, ruff без замечаний, 3 навыка валидны, секретов не найдено. Docker не запускался, скриншоты отсутствуют. Черновая сборка DOCX проходит `check_report.py` с нулём ошибок и двумя предупреждениями: не обновлён TOC и 12 из 14 источников электронные. Черновой PDF собран через LibreOffice и содержит 69 страниц; в нём обновлён TOC. Итоговый PDF должен собрать студент после вставки скриншотов.

## Порядок работы

1. Закрыть вопросы G0 в `OPEN_QUESTIONS.md` и заполнить `report_meta.json`.
2. Подготовить диаграммы и скриншоты, обновить `FACTS.md` и `CONTENT_MAP.md`.
3. Написать `report.md`, проверить отсутствие запрещённых утверждений.
4. Собрать DOCX, проверить, устранить ошибки.
5. Вставить и обновить содержание в Word, экспортировать PDF.
6. Провести визуальный контроль, подписать, загрузить, зафиксировать результат.

## Команды

Установка зависимостей сборки:

```bash
uv pip install --python .venv/bin/python -r docs/report/requirements-report.txt
```

Сборка:

```bash
.venv/bin/python docs/report/build_report.py --source docs/report/report.md --meta docs/report/report_meta.json --out docs/report/build/Отчет_MiniWiki.docx
```

Проверка:

```bash
.venv/bin/python docs/report/check_report.py --docx docs/report/build/Отчет_MiniWiki.docx --meta docs/report/report_meta.json --sources docs/report/SOURCES.md --pdf docs/report/build/Отчет_MiniWiki.pdf --out docs/report/qa_report.md
```

Проверки проекта:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python scripts/validate_skills.py
.venv/bin/python scripts/check_no_secrets.py
```

Финальная сборка после добавления скриншотов:

1. Положить 15 PNG в `docs/report/assets/screenshots/` по именам из `SCREENSHOTS.md`.
2. Собрать черновик с реальными изображениями:
```bash
.venv/bin/python docs/report/build_report.py --draft \
  --out docs/report/build/Отчет_MiniWiki.docx
```
3. Экспортировать PDF, посчитать страницы и при необходимости обновить `counts.pages` в `report_meta.json`.
4. Собрать финальный DOCX без `--draft`:
```bash
.venv/bin/python docs/report/build_report.py \
  --source docs/report/report.md \
  --meta docs/report/report_meta.json \
  --sources docs/report/SOURCES.md \
  --out docs/report/build/Отчет_MiniWiki.docx
```
5. Открыть DOCX в Word, обновить поле содержания (F9), сохранить и экспортировать PDF.
6. Прогнать `check_report.py` с итоговым PDF; ожидается 0 ошибок и только согласованное предупреждение о доле электронных источников.

## Правила

- Не подставлять вымышленные ФИО, даты, метрики и источники.
- Не использовать длинное тире U+2014, только `–`.
- Не использовать прямые кавычки, только « ».
- Не утверждать, что Docker, скриншоты или PDF готовы, пока они не созданы.
- Не изменять файлы в `docs/examples/`.
- Не коммитить `.env`, базы данных и секреты.
- Перед коммитом запускать проверки и обновлять `PROGRESS.md`.

## Ближайшие блокеры

1. Не запущен Docker, нет журнала и скриншота.
2. Нет скриншотов GigaIDE, вызовов навыков и интерфейса.
3. Нет итогового PDF после вставки скриншотов; черновой PDF на 69 страниц и обновлённое в LibreOffice содержание есть.
4. Не согласована с преподавателем доля электронных ресурсов в списке источников.
5. Не подтверждён запуск приложения вне тестового клиента.
