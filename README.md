<div align="center">

# 🧭 ResearchPilot AI

### Multi-Agent Research Intelligence Platform for Automated Literature Review, Evidence Synthesis & Research Gap Discovery

*Search real academic papers · Extract page-anchored PDFs · Synthesize with a 14-agent LangGraph pipeline · Verify claims with 6-state citation audits · Export publication-ready PDF & DOCX reviews*

<br />

[![Live App](https://img.shields.io/badge/Live%20App-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://researchpilot-ai-git-main-diksha-nishanes-projects.vercel.app/)
[![Backend API](https://img.shields.io/badge/API%20Health-Render-46E3B7?style=for-the-badge&logo=render&logoColor=0B1628)](https://researchpilot-ai-backend-0njt.onrender.com/health)
[![Swagger Docs](https://img.shields.io/badge/Swagger-API%20Docs-85EA2D?style=for-the-badge&logo=swagger&logoColor=0B1628)](https://researchpilot-ai-backend-0njt.onrender.com/docs)
[![Keep Alive](https://img.shields.io/github/actions/workflow/status/DikshaNishane/researchpilot-ai/keep-alive.yml?branch=main&style=for-the-badge&label=Keep--Alive%20Ping&logo=githubactions&logoColor=white)](https://github.com/DikshaNishane/researchpilot-ai/actions/workflows/keep-alive.yml)
[![CI](https://img.shields.io/github/actions/workflow/status/DikshaNishane/researchpilot-ai/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions&logoColor=white)](https://github.com/DikshaNishane/researchpilot-ai/actions/workflows/ci.yml)

![React 18](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-61DAFB?style=flat-square&logo=react&logoColor=0B1628)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20Python%203.12-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/Orchestration-14--Agent%20LangGraph-6366F1?style=flat-square)
![RAG](https://img.shields.io/badge/Retrieval-Hybrid%20Cosine%20%2B%20BM25%20RAG-0EA5E9?style=flat-square)
![Database](https://img.shields.io/badge/DB-SQLite%20WAL%20%7C%20PostgreSQL%20%2B%20pgvector-336791?style=flat-square&logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981?style=flat-square)

<br />

[Live Links](#-live-deployment) · [Why ResearchPilot AI](#-why-researchpilot-ai) · [Features](#-key-features) · [Architecture](#-system-architecture) · [14 Agents](#-14-agent-stateful-workflow) · [Quickstart](#-local-setup) · [Deployment](#-deployment) · [Security](#-security--privacy)

<br />

<img src="frontend/public/assets/hero-research-graph.jpg" alt="ResearchPilot AI Knowledge Graph & Evidence Synthesis" width="100%" />

</div>

---

## 🌐 Live Deployment

| Component | URL | Notes |
| :--- | :--- | :--- |
| **Web Frontend (Vercel)** | [researchpilot-ai-git-main-diksha-nishanes-projects.vercel.app](https://researchpilot-ai-git-main-diksha-nishanes-projects.vercel.app/) | React 18 + TypeScript + Vite SPA |
| **Backend API (Render)** | [researchpilot-ai-backend-0njt.onrender.com/health](https://researchpilot-ai-backend-0njt.onrender.com/health) | FastAPI + 14-Agent LangGraph + Groq primary LLM |
| **Interactive API Docs** | [researchpilot-ai-backend-0njt.onrender.com/docs](https://researchpilot-ai-backend-0njt.onrender.com/docs) | Live OpenAPI / Swagger UI |
| **Uptime Ping Endpoint** | [researchpilot-ai-backend-0njt.onrender.com/ping](https://researchpilot-ai-backend-0njt.onrender.com/ping) | `GET` + `HEAD` lightweight health probe |
| **Keep-Alive Workflow** | [GitHub Actions · Keep Render Backend Warm](https://github.com/DikshaNishane/researchpilot-ai/actions/workflows/keep-alive.yml) | Automated 12-minute ping schedule |

> **Note:** On Render free tier, SQLite storage is ephemeral and resets on restarts/redeploys. For permanent cloud persistence, attach a PostgreSQL (`pgvector`) URL via `DATABASE_URL`.

---

## 🎯 Why ResearchPilot AI?

Manual literature reviews take weeks of searching databases, parsing PDFs, tracking claims in spreadsheets, and formatting bibliographies. Generic AI chatbots hallucinate papers, invent citations, and offer zero evidence trail.

| Capability | Generic AI Chatbot | ResearchPilot AI |
| :--- | :---: | :---: |
| **Real academic metadata (OpenAlex, Crossref, arXiv, Semantic Scholar)** | ❌ Often invented | ✅ Official APIs + DOI/title deduplication |
| **Page-anchored PDF extraction & hybrid RAG retrieval** | ❌ Raw paste only | ✅ PyMuPDF / `pypdf` + Cosine & BM25 |
| **Claim-to-source verification** | ❌ No audit trail | ✅ 6-state citation verification engine |
| **Research gap honesty** | ❌ Claims "novel discovery" | ✅ Evidence-backed *suggestions* with caveats |
| **Prompt-injection protection on untrusted PDFs** | ❌ Vulnerable | ✅ `<untrusted_source_content>` sandboxing |
| **Publication-ready structured exports** | ❌ Plain text | ✅ Landscape PDF, DOCX, BibTeX, RIS & CSV |
| **Zero fabricated dashboard metrics** | ❌ Fake demo numbers | ✅ Clean `0` / empty states (`SAMPLE MODEL` labeled) |

---

## 🖼️ Visual Architecture Showcase

<table>
  <tr>
    <td width="50%" align="center">
      <img src="frontend/public/assets/workflow-architecture.jpg" alt="14-Agent LangGraph Workflow Architecture" width="100%" />
      <br />
      <sub><b>14-Agent Orchestration Pipeline</b> — Typed state, conditional routing & human approval gate</sub>
    </td>
    <td width="50%" align="center">
      <img src="frontend/public/assets/gap-discovery.jpg" alt="Layered Research Gap Discovery Matrix" width="100%" />
      <br />
      <sub><b>Evidence-Grounded Gap Engine</b> — Categorized suggestions linked to source passages & limitations</sub>
    </td>
  </tr>
</table>

---

## ✨ Key Features

### 🖥️ Modern Research Workspace (Top Horizontal Navigation)
- **Obsidian-Slate Glass UI** with scientific background art, Framer Motion route transitions, hover glow states, and spring-animated `layoutId` active navigation pill.
- **Interactive 5-Chapter Walkthrough Player** (play/pause, speed controls, timeline scrubber) and animated hero constellation canvas.
- **5 Ready-to-Explore Model Samples (`/samples`)** — one-click **Load Sample Preview** (explicitly tagged `SAMPLE MODEL`) or **Run Live AI Pipeline** on real APIs:
  1. *Agentic AI for Autonomous Educational Course Generation* (`EdTech`)
  2. *Hybrid RAG & Citation Grounding for Clinical Decision Support* (`Healthcare AI`)
  3. *Federated Learning with Differential Privacy in IoT Security* (`Cybersecurity`)
  4. *LLMs for Automated Code Review & Vulnerability Detection* (`Software Engineering`)
  5. *Transformer Architectures for Solar Energy & Grid Demand Forecasting* (`Climate Tech`)
- **Research Q&A Copilot (`/copilot`)** — chat directly with indexed papers & uploaded PDFs with inline `[1] [2]` citations, page numbers, and exact evidence excerpts.
- **4-Column Research Knowledge Graph (`/graph`)** — clean left-to-right flow (`Authors → Papers → Topics → Suggested Gaps`) with layer filters, spotlight highlighting, and Table view toggle.
- **Paper Detail & AI Inspect (`/papers/:id`)** — one-click **Generate Abstract with AI** (flagged `ai_generated_abstract=true` when publisher omits an abstract), **Generate AI Summary**, extracted PDF sections with page anchors, 6-state citation audit, and copyable **APA / IEEE / BibTeX / RIS** citations.
- **Full Research Suite** — Comparison Matrix (`/compare`), Research Gap Workspace (`/gaps`), Versioned Literature Review Editor (`/editor`), Recharts Analytics + Author/Institution & Source Coverage (`/analytics`), Export Studio (`/reports`), and Credential Status & Budget Settings (`/settings`).

### 📄 Publication-Style Exports
- **Landscape PDF** (`reportlab`) & **Styled DOCX** (`python-docx`) containing metadata cover block, **Literature Review Matrix Table**, **Suggested Research Gaps Table**, Research Questions & Objectives, scope-coverage disclaimer, and **IEEE numbered + APA 7th references**.
- **BibTeX (`.bib`)**, **RIS (`.ris`)**, and **CSV Comparison Matrix (`.csv`)**.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    UI["React 18 + TS + Vite\nTop Nav · Samples · Copilot · Graph"] --> API["FastAPI Backend\nJWT · Rate Limit · Uploads · Exports"]
    API --> DB["SQLAlchemy 2.0 + Alembic\nSQLite (WAL) / PostgreSQL + pgvector"]
    API --> WF["LangGraph 14-Agent Pipeline\nTyped State · Conditional Routing"]
    WF --> ACAD["Academic APIs\nOpenAlex · Crossref · arXiv · Semantic Scholar"]
    WF --> PDF["PyMuPDF / pypdf Extractor\nPage Anchors · SHA-256 Dedupe"]
    WF --> RAG["Hybrid RAG Retriever\nCosine + BM25 · Page References"]
    WF --> LLM["Multi-Provider LLM Failover\nGroq → OpenRouter → Gemini"]
```

---

## 🤖 14-Agent Stateful Workflow

<details>
<summary><b>Click to expand all 14 specialized LangGraph agents</b></summary>

| # | Agent | Responsibility |
| :---: | :--- | :--- |
| 1 | **Topic Analysis Agent** | Parses scope, research domain, objectives & expanded keywords |
| 2 | **Search Strategy Agent** | Generates multi-query strategies across selected academic providers |
| 3 | **Paper Retrieval Agent** | Fetches metadata from OpenAlex, Crossref, arXiv & Semantic Scholar + deduplicates |
| 4 | **Paper Screening Agent** | Scores relevance transparently against year-range & keyword criteria |
| 5 | **PDF Processing Agent** | Tracks full-text vs metadata coverage and page-anchored chunks |
| 6 | **Research Summarization Agent** | Extracts objectives, methods, datasets, models, findings & limitations |
| 7 | **Methodology Analysis Agent** | Aggregates models, datasets & experimental designs across papers |
| 8 | **Comparison Agent** | Builds structured side-by-side paper comparison matrices |
| 9 | **Research Gap Discovery Agent** | Proposes categorized gaps linked to real paper limitations & evidence snippets |
| 10 | **Research Question Agent** | Drafts research questions & objectives grounded in retrieved evidence |
| 11 | **Citation Verification Agent** | Performs 6-state metadata, link & claim-support verification |
| 12 | **Literature Review Agent** | Writes structured multi-section review citing retrieved papers only |
| 13 | **Quality Reviewer Agent** | Checks factual grounding, depth, repetition & missing references |
| 14 | **Report Generation Gate** | Holds at `awaiting_approval` until explicit human sign-off before export |

</details>

<details>
<summary><b>Click to expand the 6-state Citation Verification taxonomy</b></summary>

| Status | Meaning |
| :--- | :--- |
| `metadata_verified` | Title, authors, year, or DOI matches academic source records |
| `source_accessible` | Paper landing page or DOI URL responded to live accessibility check |
| `claim_supported` | Extracted evidence passages directly support the generated claim |
| `claim_partially_supported` | Evidence partially overlaps with the claim; human review recommended |
| `claim_unsupported` | No supporting passage found in indexed text |
| `verification_unavailable` | Insufficient full text or external metadata unavailable to verify |

</details>

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite 5, Tailwind CSS, Framer Motion, Recharts, TanStack Query, React Hook Form + Zod, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, `bcrypt`, `PyJWT`, `httpx` |
| **AI & RAG** | LangGraph (with pure-Python `StateGraph` fallback), Groq (`openai/gpt-oss-120b`), OpenRouter, Google Gemini, Hybrid Cosine + BM25 RAG |
| **PDF & Exports** | PyMuPDF (`pymupdf`) + `pypdf`, ReportLab (Landscape PDF), `python-docx` (DOCX), BibTeX / RIS / CSV |
| **Academic APIs** | OpenAlex API, Crossref API, arXiv Atom API, Semantic Scholar Graph API |
| **Database & Ops** | SQLite (WAL mode) locally, PostgreSQL 16 + `pgvector` (Docker Compose), GitHub Actions CI & Keep-Alive, Vercel + Render |

---

## 💻 Local Setup

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
# Generate a strong SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Add `ACADEMIC_CONTACT_EMAIL` and at least one LLM key (`GROQ_API_KEY`, `OPENROUTER_API_KEY`, or `GEMINI_API_KEY`) to `.env`. **Never commit `.env`.**

### 2. Run Backend (Port `8001`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```
- Swagger UI: `http://127.0.0.1:8001/docs`
- Health check: `http://127.0.0.1:8001/health`

### 3. Run Frontend (Port `5174`)
```powershell
cd frontend
npm install
npm run dev
```
- Web App: `http://127.0.0.1:5174` (Vite proxies `/api` and `/health` to `http://127.0.0.1:8001` automatically)

### 4. Optional: Docker Compose (`PostgreSQL + pgvector`)
```powershell
docker compose up --build
```

---

## ✅ Automated Testing & Verification

| Suite | Command | Scope |
| :--- | :--- | :--- |
| **Backend (`pytest`)** | `cd backend && .\.venv\Scripts\python.exe -m pytest -v` | 15/15 tests — auth, isolation, academic adapters, PDF extraction, RAG, LangGraph, citations, exports |
| **Frontend (`vitest`)** | `cd frontend && npm test` | 3/3 tests — rendering, form validation & navigation |
| **Production Build** | `cd frontend && npm run build` | TypeScript check (`tsc`) + optimized Vite bundle |

---

## 🚀 Deployment

- **Backend (Render Blueprint):** Use [render.yaml](render.yaml) (`New → Blueprint` on [render.com](https://render.com)). Configure `ACADEMIC_CONTACT_EMAIL`, `GROQ_API_KEY`, and optional fallback keys in Render's Environment tab. `SECRET_KEY` is generated automatically.
- **Keep-Alive Uptime:** Set the GitHub repository variable `RENDER_BACKEND_URL` to enable [.github/workflows/keep-alive.yml](.github/workflows/keep-alive.yml) (pings `/ping` every 12 minutes). You can also add a 5-minute HTTP monitor on [UptimeRobot](https://uptimerobot.com/) targeting `/ping`.
- **Frontend (Vercel):** Import this repo on [vercel.com/new](https://vercel.com/new) (uses root [vercel.json](vercel.json) to build `frontend/dist` with SPA rewrites) and set:
  ```env
  VITE_API_BASE_URL=https://<your-render-backend>.onrender.com/api/v1
  ```

---

## 🔐 Security & Privacy
- `bcrypt` password hashing + HS256 JWT authentication + strict per-user ownership isolation on every project, paper, document, and report.
- Fail-fast startup validation blocks weak or default `SECRET_KEY` values in production.
- PDF uploads validated by extension, `%PDF-` magic bytes, size limit, and SHA-256 deduplication inside user-isolated storage.
- Gemini API keys are sent via `x-goog-api-key` header (never query strings) so credentials never leak into HTTP exception logs.
- Uploaded PDFs and external abstracts are wrapped inside `<untrusted_source_content>` boundaries against prompt injection.
- `api_usage_logs` and `audit_logs` never store secrets or raw prompts.

---

## ⚠️ Honest Limitations
- **Research gaps are *suggestions*, not proven novel discoveries** — coverage depends on source APIs, publication date range, and retrieval quality.
- **AI-synthesized abstracts** (when publishers omit abstracts) are explicitly tagged `ai_generated_abstract=true`.
- **Model Samples** are pre-populated for instant product exploration and clearly tagged `SAMPLE MODEL`.

---

## 📚 Documentation Index
- [Project Audit](docs/PROJECT_AUDIT.md)
- [Database Architecture & ER Diagram](docs/DATABASE_ARCHITECTURE.md)
- [Required Credentials Matrix](docs/REQUIRED_CREDENTIALS.md)
- [System Architecture](docs/architecture.md)
- [API Reference](docs/api.md)
- [Multi-Agent Workflows](docs/agent-workflows.md)
- [Evaluation & Limitations](docs/evaluation.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Security Policy](SECURITY.md)

---

<div align="center">

**Built with precision for researchers, students & AI engineers.**

Released under the [MIT License](LICENSE) · ⭐ Star this repo if you find it useful!

</div>
