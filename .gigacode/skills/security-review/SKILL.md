---
name: security-review
description: "Проверяет MiniWiki на XSS, обход ролей, CSRF, утечки секретов, небезопасный SQL и traversal; запускать перед изменениями безопасности и финальной проверкой."
---

# Security Review

1. Запусти `python .gigacode/skills/security-review/scripts/grep_dangerous.py app`.
2. Проверь санитизацию Markdown, CSRF на изменяющих запросах, матрицу RBAC и экспорт путей.
3. Разбери каждое совпадение; объясни ложные срабатывания.
4. Добавь тест для найденной уязвимости и обнови `docs/ai/GOTCHAS.md` при повторяемой проблеме.
5. Выполни `pytest -q` и `ruff check .`.

См. [checklist](references/security-checklist.md).