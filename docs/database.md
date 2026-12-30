# Database Design

Normalized SQLAlchemy 2.0 schema with Alembic migrations (`backend/app/migrations/`). Works with SQLite locally and PostgreSQL 16 + `pgvector` in production.

Key tables:
- `users`, `password_reset_tokens`, `activity_logs`, `user_feedback`
- `research_projects`, `research_topics`, `search_history`
- `papers`, `paper_authors`, `project_papers`
- `uploaded_documents`, `extracted_sections`, `document_chunks`, `embedding_records`
- `research_sessions`, `agent_workflow_runs`, `agent_step_logs`
- `research_summaries`, `paper_comparisons`, `research_gap_suggestions`, `evidence_records`, `citations`
- `literature_reviews`, `review_versions`, `generated_reports`

Every table carries UUID primary keys and timezone-aware `created_at` / `updated_at` timestamps. Foreign keys enforce cascade deletes and per-user data isolation.
