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
