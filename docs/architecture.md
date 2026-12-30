# System Architecture

ResearchPilot AI separates presentation, orchestration, retrieval, storage, and external provider concerns cleanly:

- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, TanStack Query, React Hook Form + Zod, Recharts. Uses a persistent top horizontal navigation bar with animated route transitions and an interactive walkthrough player.
- **Backend (`backend/app/`)**:
  - `api/`: REST routers (`auth`, `projects`, `papers`, `workflows`, `analysis`).
  - `core/`: Settings, logging, SQLAlchemy engine, bcrypt/JWT security, prompt-injection wrapper, rate limiter, structured errors.
  - `models/`: Normalized SQLAlchemy 2.0 ORM tables.
  - `integrations/`: Academic source adapters (`openalex`, `crossref`, `arxiv`) and LLM providers (`gemini`, `groq`, `openrouter`).
  - `rag/`: Chunker, embedder, hybrid cosine + BM25 retriever.
  - `services/`: PDF extraction, retrieval/dedup, citation formatting/verification, analytics, exports.
  - `agents/` & `workflows/`: 14 specialised agent nodes orchestrated by LangGraph `StateGraph`.
