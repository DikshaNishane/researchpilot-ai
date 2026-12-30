# ResearchPilot AI — Database Architecture Proposal

**Status:** Proposal Only — **No schema changes or migrations have been applied yet.** Pending user approval.

---

## 1. Existing Schema Inspection

The current SQLAlchemy 2.0 schema (`backend/app/models/`) already defines **25 normalized tables** using UUID primary keys, foreign keys with cascade rules, and `created_at` / `updated_at` timestamps:

- **Identity & Governance:** `users`, `password_reset_tokens`, `activity_logs`, `user_feedback`
- **Projects & Search:** `research_projects`, `research_topics`, `search_history`
- **Papers & RAG:** `papers`, `paper_authors`, `project_papers`, `uploaded_documents`, `extracted_sections`, `document_chunks`, `embedding_records`
- **Multi-Agent Execution:** `research_sessions`, `agent_workflow_runs`, `agent_step_logs`
- **Synthesis & Output:** `research_summaries`, `paper_comparisons`, `research_gap_suggestions`, `evidence_records`, `citations`, `literature_reviews`, `review_versions`, `generated_reports`

### What Needs Upgrading for Production PostgreSQL + `pgvector`
1. **Do NOT duplicate existing tables** — keep all 25 existing tables and extend/add only what's missing:
   - `embeddings`: Add a native `embedding vector(768)` column (via `pgvector` extension) with an HNSW cosine index (`USING hnsw (embedding vector_cosine_ops)`) on PostgreSQL while retaining `vector_json` only for SQLite local fallback.
   - `paper_sources`: Track multi-source provenance (when the same DOI is retrieved from OpenAlex + Crossref + Semantic Scholar, store each source's raw ID, URL, citation count snapshot, and retrieval timestamp instead of overwriting).
   - `research_queries` & `search_results`: Upgrade `search_history` into reproducible query snapshots linked to the exact ranked paper IDs returned (enables **Search Reproducibility** and **Source Coverage Reports**).
   - `agent_step_logs` (extend existing, no duplicate): Add `started_at`, `ended_at`, `retry_count`, `model_provider`, `model_identifier`, `input_metadata_json`, and `human_approval_status`.
   - `citations` (extend existing): Upgrade `verification_status` to the 6-state taxonomy: `metadata_verified`, `source_accessible`, `claim_supported`, `claim_partially_supported`, `claim_unsupported`, `verification_unavailable`, plus `http_status_code`, `last_checked_at`, and `section_title`.
   - `api_usage_logs` (new): Track every LLM/embedding call (`user_id`, `project_id`, `run_id`, `provider`, `model`, `prompt_tokens`, `completion_tokens`, `estimated_cost_usd`, `latency_ms`, `status`) to enforce monthly API budgets accurately.
   - `audit_logs` (new): Immutable security/compliance events (login success/failure, password change, document upload/delete, export approval, role change — **never** logging secrets or raw PDF text).
   - **Soft deletes:** Add nullable `deleted_at` to `research_projects`, `papers`, and `uploaded_documents` so accidental deletes are recoverable.
   - **Alembic Baseline Migration:** Generate and test an initial versioned Alembic migration (`migrations/versions/0001_initial_schema.py`) so production deploys never rely on `create_all()`.

---

## 2. Target Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ research_projects : owns
    users ||--o{ password_reset_tokens : requests
    users ||--o{ audit_logs : triggers
    users ||--o{ api_usage_logs : incurs
    users ||--o{ user_feedback : submits

    research_projects ||--o{ research_topics : defines
    research_projects ||--o{ research_sessions : groups
    research_projects ||--o{ project_papers : contains
    research_projects ||--o{ research_queries : executes
    research_projects ||--o{ agent_workflow_runs : runs
    research_projects ||--o{ research_summaries : synthesizes
    research_projects ||--o{ paper_comparisons : compares
    research_projects ||--o{ research_gap_suggestions : proposes
    research_projects ||--o{ citations : tracks
    research_projects ||--o{ literature_reviews : drafts
    research_projects ||--o{ generated_reports : exports

    research_queries ||--o{ search_results : returns
    papers ||--o{ search_results : matched_in
    papers ||--o{ project_papers : linked_to
    papers ||--o{ paper_authors : written_by
    papers ||--o{ paper_sources : sourced_from
    papers ||--o{ uploaded_documents : attaches
    papers ||--o{ extracted_sections : parsed_into
    papers ||--o{ document_chunks : split_into
    papers ||--o{ research_summaries : summarized_in
    papers ||--o{ evidence_records : backs
    papers ||--o{ citations : referenced_by

    uploaded_documents ||--o{ extracted_sections : produces
    uploaded_documents ||--o{ document_chunks : indexes
    document_chunks ||--o| embedding_records : embeds
    document_chunks ||--o{ evidence_records : anchors

    research_sessions ||--o{ agent_workflow_runs : logs
    agent_workflow_runs ||--o{ agent_step_logs : records
    agent_workflow_runs ||--o{ api_usage_logs : bills

    research_gap_suggestions ||--o{ evidence_records : supported_by
    literature_reviews ||--o{ review_versions : snapshots
```

---

## 3. Recommended Indexes & Constraints

| Table | Index / Constraint | Purpose |
|---|---|---|
| `users` | `UNIQUE(email)` | Prevent duplicate accounts, fast login lookup |
| `papers` | `INDEX(owner_id, doi)`, `INDEX(owner_id, normalized_title)` | Fast per-user deduplication |
| `paper_sources` | `UNIQUE(paper_id, source_name, external_id)` | Idempotent multi-source provenance |
| `project_papers` | `UNIQUE(project_id, paper_id)` | Prevent duplicate links in a project |
| `uploaded_documents` | `INDEX(owner_id, sha256_hash)` | Duplicate PDF detection scoped per user |
| `document_chunks` | `UNIQUE(chunk_identifier)`, `INDEX(paper_id, page_number)` | Traceable page-anchored citations |
| `embedding_records` | `HNSW(embedding vector_cosine_ops)` *(PostgreSQL only)* | Fast semantic nearest-neighbor search |
| `agent_step_logs` | `INDEX(run_id, step_order)` | Ordered live Agent Execution Monitor timeline |
| `api_usage_logs` | `INDEX(user_id, created_at)` | Monthly budget calculation & cost dashboard |
| `audit_logs` | `INDEX(user_id, created_at)`, `INDEX(action)` | Security audit querying |

---

## 4. Storage & Vector Strategy

- **Local dev without Docker (lightweight, low RAM):** SQLite (`researchpilot.db`) + local hashed fallback / Gemini embeddings in `vector_json`.
- **Docker / Production:** PostgreSQL 16 + `pgvector` extension with native `VECTOR(768)` column (or `VECTOR(dim)` matched to your chosen embedding model) inside a **private Compose network** (`127.0.0.1` binding only for local tools; never exposed publicly).
- **Important note on embedding dimensions:** Gemini `text-embedding-004` outputs `768` dimensions, whereas the local offline fallback (`blake2b-ngram-256`) outputs `256` dimensions. Mixing them in one `VECTOR` column is invalid — keep `provider` + `model_name` scoped per query and store separate nullable columns or migrate cleanly once you select your primary embedding provider.
