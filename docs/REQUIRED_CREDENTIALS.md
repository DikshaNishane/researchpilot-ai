# ResearchPilot AI — Dependency & Credential Matrix

> **Security Rule:** Never paste real API keys, tokens, or passwords into chat messages, GitHub issues, README files, source code, or frontend bundles. Place secrets only in a local `.env` file (git-ignored) or your hosting provider's encrypted secrets manager.

---

## 1. Core Application & Infrastructure Credentials

| Service | Purpose | Required / Optional | Free or Paid | Credential Required | Official Registration / Docs URL | Environment Variable(s) | Current Status |
|---|---|---|---|---|---|---|---|
| **JWT Signing Secret** | Signs and verifies user login access tokens | **Required** (production) | Free (self-generated) | Random 32+ char secret string | Generate locally via `python -c "import secrets; print(secrets.token_urlsafe(48))"` | `SECRET_KEY` *(note: currently named `SECRET_KEY` in `config.py`; alias `JWT_SECRET_KEY` optional)* | Default dev value only (`.env` not created) |
| **Database (PostgreSQL + pgvector)** | Primary relational DB & semantic vector similarity search (SQLite works locally for free) | **Optional** locally / **Required** for production | Free (Docker / Supabase / Neon free tiers; paid at scale) | Connection URI | https://www.postgresql.org/docs/ · https://github.com/pgvector/pgvector | `DATABASE_URL` | Defaults to local SQLite; Docker Postgres configured but not started |
| **Redis** | Optional caching, distributed rate limiting, & background task broker | **Optional** | Free (local Docker / Upstash free tier) | Connection URI | https://redis.io/docs/latest/ | `REDIS_URL` *(not yet implemented)* | **Not implemented** (only add if approved) |
| **S3-Compatible Object Storage** | Optional cloud storage for uploaded PDFs & generated reports (local disk works initially) | **Optional** | Free tier available (Cloudflare R2, Backblaze B2) / Paid | Access key, secret key, bucket, endpoint | https://developers.cloudflare.com/r2/ | `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` *(not yet implemented)* | **Not implemented** (local disk active) |

---

## 2. Academic Research APIs

| Service | Purpose | Required / Optional | Free or Paid | Credential Required | Official Registration / Docs URL | Environment Variable(s) | Current Status |
|---|---|---|---|---|---|---|---|
| **OpenAlex** | Primary source for scholarly metadata, citation counts, open-access links, and abstracts | **Recommended (Core)** | **Free** (polite pool & API key tiers) | Optional email (`mailto`) + optional API key (adapter update needed for key) | https://openalex.org/settings/api | `ACADEMIC_CONTACT_EMAIL`, `OPENALEX_API_KEY` *(not yet wired in adapter)* | Adapter implemented (unauthenticated polite pool); **API key not yet wired** |
| **Crossref** | Authoritative DOI metadata, journal/conference venues, publisher info, authors | **Recommended (Core)** | **Free** (polite pool with email) | None required (email strongly recommended for faster polite pool) | https://www.crossref.org/documentation/retrieve-metadata/rest-api/ | `ACADEMIC_CONTACT_EMAIL` | Adapter implemented |
| **arXiv** | Open-access AI/ML/CS/Physics preprints with direct PDF links & category tags | **Recommended (Core)** | **Free** | None required | https://info.arxiv.org/help/api/index.html | None | Adapter implemented |
| **Semantic Scholar** | Rich citation graph, influential citations, TLDR summaries, and additional paper coverage | **Optional** | **Free** (rate-limited without key; higher limits with free API key) | API key recommended for reliable throughput | https://www.semanticscholar.org/product/api | `SEMANTIC_SCHOLAR_API_KEY` *(not yet implemented)* | **Not implemented** |

---

## 3. LLM & Embedding Providers

> Configure **at least one** LLM provider to enable AI summarization, research gap suggestions, literature review drafting, and paragraph regeneration. Free tiers have strict rate limits (RPM/RPD) and are **not** unlimited.

| Service | Purpose | Required / Optional | Free or Paid | Credential Required | Official Registration / Docs URL | Environment Variable(s) | Current Status |
|---|---|---|---|---|---|---|---|
| **Google Gemini** | **Recommended primary LLM** + `text-embedding-004` neural embeddings | **Recommended** (at least 1 LLM required for AI synthesis) | Free tier available (rate-limited) / Pay-as-you-go | API key | https://aistudio.google.com/ · https://ai.google.dev/gemini-api/docs | `GEMINI_API_KEY` | Provider adapter implemented; **key not configured** |
| **Groq** | **Recommended secondary/fallback LLM** (very fast Llama/Mixtral inference) | **Optional** (recommended fallback) | Free tier available (rate-limited) / Paid | API key | https://console.groq.com/keys · https://console.groq.com/docs/quickstart | `GROQ_API_KEY` | Provider adapter implemented; **key not configured** |
| **OpenRouter** | Optional multi-model gateway (access Claude, GPT, DeepSeek, Llama, Gemini via 1 key) | **Optional** | Some free models (rate-limited) / Pay-per-token | API key | https://openrouter.ai/settings/keys · https://openrouter.ai/docs/quickstart | `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL` | Provider adapter implemented; **key not configured** |

---

## 4. Optional Authentication & Email Services

| Service | Purpose | Required / Optional | Free or Paid | Credential Required | Official Registration / Docs URL | Environment Variable(s) | Current Status |
|---|---|---|---|---|---|---|---|
| **Google OAuth 2.0** | "Sign in with Google" SSO | **Optional** | Free | Client ID & Client Secret | https://console.cloud.google.com/apis/credentials | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` *(not yet implemented)* | **Not implemented** |
| **GitHub OAuth** | "Sign in with GitHub" SSO | **Optional** | Free | Client ID & Client Secret | https://github.com/settings/developers | `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` *(not yet implemented)* | **Not implemented** |
| **SMTP / Transactional Email** | Sends real verification & password-reset emails (e.g., Resend, Brevo, Gmail SMTP) | **Optional** (needed for real prod reset emails) | Free tiers available (e.g., Resend 3,000 emails/mo) / Paid | SMTP host/port/user/password or API key | https://resend.com/docs | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` *(not yet implemented)* | **Not implemented** (dev mode returns preview token) |

---

## 5. Variables Actually Used Right Now by `backend/app/core/config.py`

These are already wired into the existing codebase:
- `APP_NAME`, `APP_ENV`, `DEBUG`, `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `CORS_ORIGINS`
- `DATABASE_URL`, `UPLOAD_DIR`, `MAX_UPLOAD_MB`
- `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`
- `ACADEMIC_CONTACT_EMAIL`, `ACADEMIC_REQUEST_TIMEOUT_SECONDS`
- `LLM_PROVIDER`, `LLM_MODEL`, `LLM_MODEL_SUMMARY`, `LLM_MODEL_GAP`, `LLM_MODEL_REVIEW`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`
- `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL`, `EMBEDDING_PROVIDER`
- Frontend: `VITE_API_BASE_URL` (public non-secret URL only!)

Variables marked *"not yet implemented"* above will **only** be added if you approve those features during onboarding.
