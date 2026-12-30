# ResearchPilot AI — Multi-Agent Research Intelligence Platform

> **Autonomous Literature Review, Evidence Synthesis, Citation Verification & Research Gap Discovery — powered by a 14-Agent LangGraph Workflow, Real Academic APIs, Hybrid RAG, and Multi-Provider LLM Failover.**

![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-61DAFB?style=flat-square&logo=react&logoColor=0B1628)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20Python%203.12+-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/Agents-14--Agent%20LangGraph-6366F1?style=flat-square)
![PostgreSQL](https://img.shields.io/badge/Database-SQLite%20%7C%20PostgreSQL%20%2B%20pgvector-336791?style=flat-square&logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981?style=flat-square)

---

## Why ResearchPilot AI?

Traditional literature reviews take weeks of manually searching databases, reading dense PDFs, copying notes into spreadsheets, cross-checking claims, and formatting references. Basic AI chatbots invent fake papers, hallucinate citations, and offer zero traceability.

**ResearchPilot AI** solves this with a rigorous, full-stack, evidence-grounded engineering architecture:
- **Real scholarly metadata only** — OpenAlex, Crossref, arXiv, and Semantic Scholar adapters with DOI & normalized-title deduplication.
- **Zero fabricated metrics** — Empty projects display `0` and clean empty states. Sample templates are explicitly labeled **`SAMPLE MODEL`**.
- **Human-in-the-loop governance** — Research gaps are strictly framed as *suggestions* bounded by source/date coverage, and final conclusions pause at a human approval gate before export.
- **Prompt-injection defense** — External PDF and abstract text is wrapped inside `<untrusted_source_content>` delimiters so document text can never override agent instructions.

---

## Key Features

### Advanced Frontend Workspace (Top Horizontal Navigation)
- **Obsidian-Slate Glass UI** with custom scientific background, Framer Motion route transitions, glowing hover effects, and spring-animated `layoutId` active nav pill.
- **Interactive Product Walkthrough Player** (5 chapters, play/pause, speed toggle, timeline scrubber) + animated constellation hero canvas.
- **5 Ready-to-Explore Model Samples** (`/samples`): one-click **Load Sample Preview** (instant complete workspace) or **Run Live AI Pipeline** on real APIs:
  1. Agentic AI for Autonomous Educational Course Generation *(EdTech)*
  2. Hybrid RAG & Citation Grounding for Clinical Decision Support *(Healthcare AI)*
  3. Federated Learning with Differential Privacy in IoT Security *(Cybersecurity)*
  4. LLMs for Automated Code Review & Vulnerability Detection *(Software Engineering)*
  5. Transformer Architectures for Solar Energy & Grid Demand Forecasting *(Climate Tech)*
- **Research Q&A Copilot** (`/copilot`): chat directly with your indexed papers & PDFs with inline `[1] [2]` citations, page numbers, and exact evidence excerpts.
- **Clean 4-Column Research Knowledge Graph** (`/graph`): interactive left-to-right flow (`Authors → Papers → Topics → Suggested Gaps`) with layer filters, spotlight highlighting, and Table view toggle.
- **Paper Detail & One-Click AI Inspect** (`/papers/:id`): **Generate Abstract with AI** (transparently flagged when synthesized from PDF/metadata), **Generate AI Summary**, extracted PDF sections with page anchors, 6-state citation claim auditor, and copyable **APA / IEEE / BibTeX / RIS** citations.
- **Comparison Matrix** (`/compare`), **Research Gap Workspace** (`/gaps`), **Versioned Literature Review Editor** (`/editor`), **Real Recharts Analytics + Author/Institution & Source Coverage** (`/analytics`), **Publication-Style Export Studio** (`/reports`), and **Credential Presence & Monthly Spend Settings** (`/settings`).

### 14-Agent Stateful Orchestration (`LangGraph`)
1. **Topic Analysis Agent** — Scope, objectives & expanded keywords
2. **Search Strategy Agent** — Multi-query strategy across academic sources
3. **Paper Retrieval Agent** — OpenAlex / Crossref / arXiv / Semantic Scholar + dedupe
4. **Paper Screening Agent** — Transparent year-range & keyword relevance scoring
5. **PDF Processing Agent** — Full-text vs metadata coverage & chunk counts
6. **Research Summarization Agent** — Objectives, methods, datasets, models, findings, limitations
7. **Methodology Analysis Agent** — Cross-paper methods & datasets aggregation
8. **Comparison Agent** — Structured side-by-side matrix
9. **Research Gap Discovery Agent** — Categorized gap suggestions with evidence excerpts & caveats
10. **Research Question Agent** — Drafted research questions & objectives
11. **Citation Verification Agent** — **6-state audit** (`metadata_verified`, `source_accessible`, `claim_supported`, `claim_partially_supported`, `claim_unsupported`, `verification_unavailable`)
12. **Literature Review Agent** — Structured multi-section review citing retrieved papers only
13. **Quality Reviewer Agent** — Structure, word depth & citation linkage checks
14. **Report Generation Gate** — Holds at `awaiting_approval` until human sign-off

### Publication-Style Exports
- **Landscape PDF** (`reportlab`) & **Styled DOCX** (`python-docx`) with metadata cover block, **Literature Review Matrix Table**, **Suggested Research Gaps Table**, Research Questions & Objectives, scope caveat callout, and **IEEE numbered + APA 7th references**.
- **BibTeX (`.bib`)**, **RIS (`.ris`)**, and **CSV Matrix (`.csv`)**.

---

## System Architecture

```mermaid
flowchart LR
    UI["React + TS + Vite + Framer Motion\nTop Nav · Samples · Copilot · Graph"] --> API["FastAPI Backend\nJWT · Rate Limit · Uploads · Exports"]
    API --> DB["SQLAlchemy 2.0 + Alembic\nSQLite (WAL) / PostgreSQL + pgvector"]
    API --> WF["LangGraph 14-Agent Pipeline\nTyped State · Conditional Routing"]
    WF --> ACAD["Academic Adapters\nOpenAlex · Crossref · arXiv · Semantic Scholar"]
    WF --> PDF["PyMuPDF / pypdf Extractor\nPage Anchors · SHA-256 Dedupe"]
    WF --> RAG["Hybrid RAG Retriever\nCosine + BM25 · Page References"]
    WF --> LLM["Failover LLM Router\nGroq · OpenRouter · Gemini"]
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite 5, Tailwind CSS, Framer Motion, Recharts, TanStack Query, React Hook Form + Zod, Lucide Icons |
| **Backend** | Python 3.12+ (tested on 3.14), FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, `bcrypt`, `PyJWT`, `httpx` |
| **AI & RAG** | LangGraph (with pure-Python fallback), Groq (`openai/gpt-oss-120b`), OpenRouter, Google Gemini, Hybrid Cosine + BM25 RAG |
| **Document & Export** | PyMuPDF (`pymupdf`) + `pypdf`, ReportLab (PDF), `python-docx` (DOCX), BibTeX / RIS / CSV |
| **Academic Sources** | OpenAlex API, Crossref API, arXiv Atom API, Semantic Scholar Graph API |
| **Database & DevOps** | SQLite (WAL mode) locally, PostgreSQL 16 + `pgvector` via Docker Compose, GitHub Actions CI, Vercel + Render |

---

## Local Setup (Windows PowerShell)

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
# Generate a strong local SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Open `.env` and add `ACADEMIC_CONTACT_EMAIL` and at least one LLM key (`GROQ_API_KEY`, `GEMINI_API_KEY`, or `OPENROUTER_API_KEY`). **Never commit `.env`.**

### 2. Start Backend (Port `8001`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```
API Swagger docs: `http://127.0.0.1:8001/docs`

### 3. Start Frontend (Port `5174`)
```powershell
cd frontend
npm install
npm run dev
```
Web app: `http://127.0.0.1:5174`

---

## Automated Tests

```powershell
# Backend (15/15 pytest tests — mocked external APIs, isolated temp DB)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend (3/3 vitest tests + TypeScript production build)
cd frontend
npm test
npm run build
```

---

## Deployment

### Frontend → Vercel
1. Push this repo to GitHub.
2. Import the repo on [vercel.com/new](https://vercel.com/new) (the root [vercel.json](vercel.json) automatically builds `frontend/dist` and handles SPA route rewrites).
3. Add the environment variable:
   - `VITE_API_BASE_URL` = `https://<your-backend-url>/api/v1`
4. Deploy!

### Backend → Render (Free Blueprint)
1. Click **New → Blueprint** on [render.com](https://render.com) and select this repo ([render.yaml](render.yaml) is preconfigured).
2. Set `CORS_ORIGINS` to your Vercel URL (e.g., `https://researchpilot-ai.vercel.app`) and paste your API keys securely in Render's Environment tab.

### Full-Stack Local Docker (`pgvector`)
```powershell
docker compose up --build
```

---

## Security & Privacy
- `bcrypt` password hashing + HS256 JWT auth + strict per-user ownership isolation on every endpoint.
- Production fail-fast check rejects default/weak `SECRET_KEY`.
- Uploaded PDFs validated by extension, `%PDF-` magic bytes, size limit, and SHA-256 deduplication inside user-isolated storage.
- Gemini keys are sent via `x-goog-api-key` header (never query strings) so keys never leak into error logs.
- `api_usage_logs` and `audit_logs` never store secrets or raw prompts.

---

## Documentation
- [Project Audit](docs/PROJECT_AUDIT.md)
- [Database Architecture & ER Diagram](docs/DATABASE_ARCHITECTURE.md)
- [Required Credentials Matrix](docs/REQUIRED_CREDENTIALS.md)
- [System Architecture](docs/architecture.md)
- [API Reference](docs/api.md)
- [Multi-Agent Workflows](docs/agent-workflows.md)
- [Evaluation & Limitations](docs/evaluation.md)

## License
MIT License — see [LICENSE](LICENSE).
