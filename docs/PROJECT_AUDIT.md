# ResearchPilot AI — Complete Technical Audit

**Audit Date:** 2026-12-26  
**Workspace:** `c:\Users\diksh\all 10 projects\1st reseachai`  
**Audit Scope:** Full read-only inspection of frontend, backend, database schema, authentication, LLM providers, multi-agent workflow, RAG pipeline, academic APIs, PDF extraction, storage, tests, Docker/CI, and environment configuration. No secret values are printed or inspected.

---

## Executive Summary

ResearchPilot AI currently has a complete, tested **v1.0 full-stack foundation** (React + TypeScript + Framer Motion frontend with top horizontal navigation, FastAPI backend, SQLAlchemy 2.0 normalized schema, real OpenAlex/Crossref/arXiv adapters, PyMuPDF PDF extraction, hybrid RAG fallback, 14-agent orchestration graph, citation verification, real Recharts analytics, PDF/DOCX/BibTeX/RIS/CSV exports, Docker Compose config, and automated tests).

However, **no live `.env` file, no LLM API keys, no Git repository initialization, no generated Alembic version migration script, and no live PostgreSQL/pgvector instance** are currently configured. Several advanced production capabilities requested in the upgrade brief (Agent Execution Monitor UI with retry/model observability, Semantic Scholar adapter, `pgvector` native vector column/index migration, OAuth/SMTP email, granular 6-status citation verification, Research Knowledge Graph UI, Author/Institution Analytics, Search Reproducibility replay, Source Coverage Report, API usage/cost ledger, audit logs, and quantitative evaluation suite) are either partially implemented or not yet implemented.

---

## System & Environment Facts (Verified Read-Only)

| Check | Result | Notes |
|---|---|---|
| Operating System | Windows (PowerShell 5.1) | Host also enforces Windows Application Control (blocked `pytest.exe` launcher and `langgraph_sdk`'s `meteorjson` DLL; `python -m pytest` and fallback graph work). |
| Project Folder | `c:\Users\diksh\all 10 projects\1st reseachai` | Contains `backend/`, `frontend/`, `docs/`, `.github/`, `docker-compose.yml`. |
| Python | `3.14.5` (`backend\.venv` present) | All dependencies from `backend/requirements.txt` installed cleanly. |
| Node.js / npm | `v24.15.0` / `11.12.1` (`frontend\node_modules` present) | `tsc && vite build` succeeds cleanly. |
| Git | Installed (`C:\Program Files\Git\cmd\git.exe`), **NOT initialized** in project folder | No `.git` directory or GitHub remote exists yet. |
| Docker Desktop | `Docker version 29.6.2` CLI found at `C:\Program Files\Docker\Docker\resources\bin\docker.exe` | Need user confirmation that Docker Desktop daemon & WSL2 backend are active (sandbox blocked `config.json` & `wsl --status`). |
| PostgreSQL (`psql`) | Not found on `PATH` | No local Postgres CLI detected. |
| Redis (`redis-server`) | Not found on `PATH` | Not currently used by the codebase. |
| Tesseract OCR | Not found on `PATH` | Scanned PDFs are flagged `needs_ocr=True` rather than OCR'd automatically. |
| `.env` / `backend/.env` | **Not present** (`False`) | Only `.env.example` exists with empty credential placeholders. |
| `backend/researchpilot.db` | **Not present** (`False`) | Created automatically on server boot via `init_db()`. |

---

## Detailed Component Audit (14 Required Areas)

Classification key:
- **Already implemented and working**
- **Implemented but needs improvement**
- **Partially implemented**
- **Not implemented**
- **Requires external credentials**
- **Requires user decision**

| # | Component | Current Implementation (Inspected) | Classification | Key Gaps / Next Steps |
|---|---|---|---|---|
| 1 | **Frontend Framework & UI** | React 18, TypeScript, Vite 5, Tailwind CSS 3, Framer Motion 11, Lucide icons, Recharts 2, TanStack Query 5, React Hook Form + Zod. Persistent **top horizontal navigation bar** (`AppShell.tsx`) with `layoutId` active pill, project switcher, `Ctrl+K` palette, responsive mobile drawer, interactive 5-chapter walkthrough player (`ProductWalkthroughPlayer.tsx`), animated canvas (`ResearchNetworkCanvas.tsx`), 3 custom editorial images in `frontend/public/assets/`. 13 routes implemented; `tsc && vite build` passes. | **Already implemented and working** | Missing live Agent Execution Monitor timeline view (rich telemetry, retries, token/cost breakdown), Research Knowledge Graph interactive view, Author/Institution analytics charts, Source Coverage Report page, and bundle code-splitting (`index.js` is ~1.06 MB gzipped ~307 KB). |
| 2 | **Backend Framework & API Architecture** | Modular FastAPI app (`backend/app/{api,core,models,schemas,services,agents,workflows,rag,integrations,workers,utils,tests,migrations}`), Pydantic v2 schemas, CORS, security headers, sliding-window in-memory rate limiter, structured JSON error handlers, `/health` & `/api/v1/system/status`. | **Implemented but needs improvement** | In-memory rate limiter resets on restart and is single-process only; no Redis-backed limiter/broker yet; workflow execution runs inline inside the HTTP request rather than as an async background task with real-time polling/SSE status. |
| 3 | **Database & Schema** | SQLAlchemy 2.0 ORM (`backend/app/models/{user,project,paper,analysis}.py`) with **24 normalized tables** (`users`, `password_reset_tokens`, `activity_logs`, `user_feedback`, `research_projects`, `research_topics`, `search_history`, `papers`, `paper_authors`, `project_papers`, `uploaded_documents`, `extracted_sections`, `document_chunks`, `embedding_records`, `research_sessions`, `agent_workflow_runs`, `agent_step_logs`, `research_summaries`, `paper_comparisons`, `research_gap_suggestions`, `evidence_records`, `citations`, `literature_reviews`, `review_versions`, `generated_reports`). Defaults to SQLite locally. Alembic config exists (`alembic.ini`, `env.py`, `script.py.mako`). | **Implemented but needs improvement** | **No generated Alembic revision files** under `migrations/versions/` yet (currently uses `Base.metadata.create_all`). `embedding_records.vector_json` stores JSON arrays rather than native `pgvector` `VECTOR(dim)` columns/HNSW indexes. Missing `api_usage_logs` (cost/token ledger), dedicated `audit_logs`, `paper_sources` multi-source provenance table, `research_queries` / `search_results` join records, and soft-delete (`deleted_at`) columns. |
| 4 | **Authentication & Authorization** | Email/password registration, login, stateless logout, profile update, password change, hashed password-reset token flow (`bcrypt` cost 12 + `PyJWT` HS256). Ownership checks via `get_owned_project` and `owner_id` filters on every endpoint. | **Implemented but needs improvement** | No refresh-token rotation / server-side revocation list; no email verification; password reset only returns a dev-mode preview token (no SMTP/Resend email integration); no Google/GitHub OAuth. |
| 5 | **LLM Provider Integrations** | Provider-independent interface (`LLMProvider`) in `backend/app/integrations/llm/` supporting **Gemini**, **Groq**, and **OpenRouter** via `httpx` REST, retries with exponential backoff, JSON mode extraction, token tracking, and per-task model overrides (`summary`, `gap`, `review`). Returns HTTP `503` cleanly when unconfigured. | **Requires external credentials** | Needs real API key(s) in local `.env` to verify live calls. No automatic **primary → fallback provider failover** (e.g., Gemini → Groq on 429/5xx) yet; no per-user monthly budget enforcement or `api_usage_logs` cost tracking table. |
| 6 | **LangGraph / Multi-Agent Workflows** | All **14 specialised agent nodes** in `backend/app/agents/research_agents.py`, typed `ResearchWorkflowState`, conditional routing (`no_papers` early exit), step logging (`AgentStepLog`), and human approval gate (`awaiting_approval` → `/approve`). Includes pure-Python `StateGraph` fallback when `langgraph_sdk`'s `meteorjson` DLL is blocked by Windows App Control. | **Implemented but needs improvement** | Currently lacks true real-time streaming/polling (`agent_execution_steps` timestamps `started_at`/`ended_at`, `retry_count`, `model_provider`, `model_identifier`, input/output metadata are only partially stored), background job execution (so UI can watch agents progress live), and automatic LangGraph checkpoint persistence (`SqliteSaver`/`PostgresSaver`). |
| 7 | **RAG & Embedding Implementation** | Sentence-aware chunker preserving `document_id`, `paper_id`, `page_number`, `section_title`, `source_url`, `chunk_identifier`. Hybrid retrieval combining cosine similarity (0.55) + BM25-like lexical score (0.45), deduplication, and metadata filtering. Uses Gemini `text-embedding-004` when `GEMINI_API_KEY` is present, otherwise explicit deterministic `local-hashed-tfidf` (256-dim). | **Partially implemented** | Needs native `pgvector` similarity SQL queries on PostgreSQL, richer claim-to-evidence traceability across every review paragraph, and **6-state citation verification** (`metadata_verified`, `source_accessible`, `claim_supported`, `claim_partially_supported`, `claim_unsupported`, `verification_unavailable`) instead of the current 3 statuses (`verified`, `metadata_only`, `flagged`). |
| 8 | **Academic Paper Retrieval** | Real async adapters for **OpenAlex** (with inverted-index abstract reconstruction & polite `mailto`), **Crossref** (JATS stripping & DOI normalization), and **arXiv** (Atom XML parser). Deduplication by normalized DOI & title Jaccard similarity (≥ 0.92). Respects timeouts and partial-source failure handling. | **Already implemented and working** *(live network unverified in sandbox)* | OpenAlex adapter does **not** currently read `OPENALEX_API_KEY` (only `ACADEMIC_CONTACT_EMAIL`). **Semantic Scholar API adapter** is not implemented yet. No Search Reproducibility snapshot/replay (`search_results` per query) or Source Coverage Report. |
| 9 | **PDF Processing** | `backend/app/services/pdf_service.py` using `pymupdf` (with `pypdf` fallback): extension + `%PDF-` magic byte + max size validation, SHA-256 duplicate detection, page-by-page extraction, heuristic heading/section segmentation, table detection count, encrypted/corrupt rejection, and `needs_ocr` detection for low-text scanned PDFs. | **Already implemented and working** | No automatic OCR invocation when Tesseract is installed (only hint message). No malware scanning hook (e.g., ClamAV optional hook for multi-tenant cloud). Table extraction stores count only, not structured table text/markdown. |
| 10 | **File Storage Architecture** | Local disk storage under `UPLOAD_DIR/{owner_id}/` (UUID-prefixed sanitized filenames) and `UPLOAD_DIR/{owner_id}/reports/`. User-isolated access via authenticated API endpoints. | **Implemented but needs improvement** | No S3-compatible object storage adapter (e.g., Cloudflare R2 / AWS S3 / MinIO) for stateless cloud deployment; no automated backup script or retention policy. |
| 11 | **Existing Tests & Evaluation** | Backend: 11 `pytest` tests (mocked external APIs, isolated temp SQLite DB) covering adapters, prompt injection, auth/isolation, search/dedupe/RAG/citations/exports, PDF extraction/dedupe, and LLM-less workflow routing (**all 11 passing**). Frontend: 3 `vitest` tests covering landing page, Zod login validation, and walkthrough chapter switching (**all 3 passing**). | **Implemented but needs improvement** | **No quantitative evaluation suite** yet (retrieval precision@k/recall@k on a labelled test set, citation metadata accuracy, claim-evidence support scoring, latency/token/cost benchmarking). Note: `test_pipeline.py` uses mocked APIs, not live integration tests. |
| 12 | **Docker & Deployment Config** | `docker-compose.yml` (db `pgvector/pgvector:pg16`, backend, frontend nginx), `backend/Dockerfile` (`python:3.12-slim`), `frontend/Dockerfile` (`node:20-alpine` + `nginx:1.27-alpine`), `.github/workflows/ci.yml`. | **Implemented but needs improvement** | `docker-compose.yml` exposes Postgres port `5432` directly to host (`"5432:5432"` — should be bound to `127.0.0.1:5432` or internal-only for safety), has **no memory limits** for constrained dev machines, and **no optional Redis profile**. Never actually built/tested with `docker compose` yet. |
| 13 | **Environment Variables & Config** | `.env.example` documents safe empty placeholders; `.gitignore` excludes `.env`, `*.db`, `uploads/`, `node_modules/`, `.venv/`. Backend reads via `pydantic-settings` without printing secrets. | **Requires external credentials** | Actual `.env` file does not exist yet. Missing placeholders for `OPENALEX_API_KEY`, `SEMANTIC_SCHOLAR_API_KEY`, `REDIS_URL`, `GOOGLE_CLIENT_ID/SECRET`, `GITHUB_CLIENT_ID/SECRET`, `SMTP_*`, `S3_*`, and `MONTHLY_BUDGET_USD` (only add the ones approved by the user!). |
| 14 | **Requested Advanced Features & Incomplete Items** | Core comparison matrix, gap workspace, editor with versions, reports export, and analytics charts exist. | **Not implemented / Requires user decision** | Not yet implemented: **Research Knowledge Graph** interactive visualization, **Author & Institution Analysis** charts, **Agent Execution Monitor** live timeline (with retries, model IDs, token/cost tracking, SSE/polling), **Search Reproducibility & Source Coverage Report**, **Granular 6-status citation verification** (including live DOI/URL accessibility check), **LLM fallback failover & budget guard**, **GitHub issue/task checklist**, **real application screenshots**, and **production backup/recovery docs**. |

---

## Minor Existing Issues Identified
1. **Default insecure `SECRET_KEY` fallback** in `backend/app/core/config.py`: acceptable strictly for local dev, must fail fast at startup if `APP_ENV=production` and secret is unchanged or `< 32` chars.
2. **Duplicate/typo-prone workflow timing**: `backend/app/workflows/langgraph_workflow.py` executes synchronously inside the HTTP POST request; on large paper sets with live LLMs, requests can take >30–60s. Needs async background execution with real DB status polling.
3. **Frontend bundle warning**: Vite reports `index.js` is `1,064 kB` minified (`306.9 kB` gzipped); lazy-loading routes via `React.lazy` will improve initial load speed.
4. **React Router v7 deprecation notices** in Vitest stderr (`v7_startTransition`, `v7_relativeSplatPath`).
5. **Recharts v2 maintenance notice** from `npm install` (`recharts@2.15.4` works cleanly; upgrading to v3 is optional and not required right now).
6. **Windows Application Control host constraint**: `pytest.exe` and `langgraph_sdk`'s `meteorjson` `.pyd` are blocked locally on this machine (handled cleanly by `python -m pytest` and the pure-Python `StateGraph` fallback; Docker Linux runs native `langgraph`).
7. **Empty-by-design live features**: Without `.env` API keys, AI summaries, research gap discovery, and literature review generation correctly return `503` / `skipped`.

---

## Summary of Files Not Modified During Audit
Per the strict workflow rules, **no code, dependencies, database schemas, or `.env` files were modified or created** during this audit—only documentation reports (`docs/PROJECT_AUDIT.md`, `docs/REQUIRED_CREDENTIALS.md`, `docs/DATABASE_ARCHITECTURE.md`).
