# Security Policy

## Reporting a Vulnerability
Do not open public issues for security vulnerabilities. Report them privately to the repository maintainer with steps to reproduce and affected endpoints.

## Built-In Protections
- Passwords hashed with `bcrypt` (cost factor 12).
- Signed JWT authentication with ownership checks on every project, paper, document, workflow, and report route.
- Uploaded PDFs validated by extension, magic bytes (`%PDF-`), and size limit (`MAX_UPLOAD_MB`), stored under UUID filenames isolated per user.
- Prompt-injection hygiene: untrusted external text is sanitized and wrapped inside `<untrusted_source_content>` XML tags before entering LLM prompts.
- Sliding-window rate limiting and standard security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- Secrets managed exclusively via environment variables and never bundled into the frontend.
