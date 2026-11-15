# Security

- Hash passwords with Argon2id; never log or return passwords.
- Sanitize rendered Markdown HTML with `nh3`; keep Jinja autoescaping enabled.
- Use parameterized SQL through the project database layer.
- Load secrets only from environment variables; never commit `.env`.
- Require CSRF tokens for state-changing requests and compare with `secrets.compare_digest`.
- Enforce permissions on the server for every protected route.
- Validate every page path before using it in storage or ZIP export.