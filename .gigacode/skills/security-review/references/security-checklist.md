# Security checklist

- Markdown output passes through `nh3.clean` with an allowlist.
- Every write request validates a CSRF token with constant-time comparison.
- Readers see only pages tagged `public`; editors cannot export or manage users.
- Page paths reject empty, dot, dot-dot, absolute, and unsafe segments.
- SQL uses placeholders. Secrets are environment variables, never source literals.
