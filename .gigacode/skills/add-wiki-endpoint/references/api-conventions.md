# API conventions

- API routes use `/api/<resource>` and explicit HTTP methods.
- Return 201 for creation, 204 for successful deletion, 404 for missing records, and 409 for duplicate paths.
- Check authorization on the server. Require CSRF for every state-changing request.
- Document role requirements, payload fields, and status codes in `docs/api.md`.
