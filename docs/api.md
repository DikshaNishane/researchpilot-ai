# API Reference

Base URL: `/api/v1` (Interactive OpenAPI docs available at `/docs`).

## Authentication
- `POST /auth/register` — Create user account
- `POST /auth/login` — Obtain JWT access token
- `POST /auth/logout` — Stateless logout acknowledgement
- `GET /auth/me` / `PATCH /auth/me` — Read / update profile
- `POST /auth/change-password` — Change password
- `POST /auth/forgot-password` / `POST /auth/reset-password` — Reset token flow

## Projects & Dashboard
- `GET /dashboard` — Real KPI counts, recent projects, activity, runs, LLM status
- `GET /projects`, `POST /projects`, `GET /projects/{id}`, `PATCH /projects/{id}`, `DELETE /projects/{id}`
- `GET /projects/{id}/search-history`

## Papers, PDF & RAG
- `POST /papers/search` — Search OpenAlex, Crossref, arXiv with dedupe and auto-save
- `GET /papers`, `GET /papers/{id}`, `DELETE /papers/{id}`
- `POST /papers/upload` — Multipart PDF upload, extraction, sectioning, and chunk indexing
- `POST /projects/{id}/papers`, `PATCH /projects/{id}/papers/{paper_id}`
- `POST /rag/search` — Hybrid cosine + keyword passage retrieval with page anchors

## Multi-Agent Workflows
- `POST /projects/{id}/workflows/run` — Execute LangGraph 14-agent pipeline
- `GET /projects/{id}/workflows`, `GET /workflows/{run_id}`
- `POST /workflows/{run_id}/approve` — Human approval gate

## Synthesis, Analytics & Exports
- `POST /comparisons`, `GET /projects/{id}/comparisons`
- `POST /gaps/analyze`, `GET /projects/{id}/gaps`, `PATCH /gaps/{gap_id}`
- `POST /citations/verify`, `GET /projects/{id}/citations`
- `POST /reviews/generate`, `GET /projects/{id}/reviews`, `PATCH /reviews/{id}`
- `POST /reviews/{id}/regenerate-paragraph`
- `GET /analytics?project_id=...`
- `POST /reports/export`, `GET /projects/{id}/reports`, `GET /reports/{id}/download`
- `POST /feedback`
