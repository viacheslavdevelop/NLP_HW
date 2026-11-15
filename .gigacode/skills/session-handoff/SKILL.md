---
name: session-handoff
description: "Завершает сессию MiniWiki: обновляет PROGRESS.md, фиксирует решения и ошибки и проверяет полноту памяти; применять в конце каждой рабочей сессии."
---

# Session Handoff

1. Прочитай `docs/ai/PROJECT.md`, `PROGRESS.md`, `DECISIONS.md` и `GOTCHAS.md`.
2. Обнови статус, сделанное, проверки, блокеры и три ближайшие задачи в `PROGRESS.md`.
3. Добавь значимое архитектурное решение в `DECISIONS.md`, повторяемую ошибку в `GOTCHAS.md`.
4. Запусти `python .gigacode/skills/session-handoff/scripts/check_handoff.py`.
5. Покажи результат проверок и список изменённых файлов.

Шаблоны находятся в `assets/`.