# Gotchas

## GOTCHA-001 — Python command name

- Symptom: `python` is not found on the current Mac.
- Cause: the executable is exposed as `python3`.
- Fix: use `python3` for local checks and document the environment requirement.

## GOTCHA-002 — Dependencies not installed

- Symptom: importing `app.main` raises `ModuleNotFoundError: fastapi`.
- Cause: the project's requirements have not yet been installed.
- Fix: install `requirements-dev.txt` before runtime checks.

## GOTCHA-003 — Duplicate `/login` route shadowed the new UI

- Symptom: the new Jinja login page did not render after the UI refactor; the old minimal HTML form appeared instead.
- Cause: `auth.py` still defined HTML `GET/POST /login` and was registered before `ui.py`; Starlette uses the first matching route.
- Fix: remove HTML login handlers from `auth.py`, keep API login under `/api/auth/login`, and keep the single HTML owner in `ui.py`.
- Prevention: one owner per HTML route; keep API and web handlers in separate modules and check router order when adding routes.

## GOTCHA-004 — Reader saw tags from private pages

- Symptom: a reader could see tag names that belonged only to pages without the `public` tag.
- Cause: the tags query returned every tag from `tags` without checking whether the reader could access at least one page with that tag.
- Fix: add `visible_tags()` in `app/discovery.py`; for readers it joins `page_tags` with pages that have the `public` tag and returns only tags reachable through those pages. The HTML sidebar and tag routes use the same helper.
- Prevention: every reader-facing query must be filtered by the same visibility rule as the page query; add a regression test when a new aggregate endpoint is introduced.
- Evidence: `tests/test_ui.py::test_reader_does_not_see_private_tags`; `docs/ai/PROGRESS.md` records the leak and the fix.
