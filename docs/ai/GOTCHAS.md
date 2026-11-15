# Gotchas

## GOTCHA-001 — Python command name

- Symptom: `python` is not found on the current Mac.
- Cause: the executable is exposed as `python3`.
- Fix: use `python3` for local checks and document the environment requirement.

## GOTCHA-002 — Dependencies not installed

- Symptom: importing `app.main` raises `ModuleNotFoundError: fastapi`.
- Cause: the project's requirements have not yet been installed.
- Fix: install `requirements-dev.txt` before runtime checks.