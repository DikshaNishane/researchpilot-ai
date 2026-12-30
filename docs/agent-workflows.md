# Multi-Agent Workflow (LangGraph)

The stateful `ResearchWorkflowState` graph runs through 14 specialised nodes with conditional routing:

1. **Topic Analysis Agent** — Refines scope, objectives, and expanded keywords.
2. **Search Strategy Agent** — Builds targeted query variations across configured sources.
3. **Paper Retrieval Agent** — Executes OpenAlex, Crossref, and arXiv adapters and deduplicates results.
   - *Conditional Route:* If `paper_count == 0`, terminates early with a clear `partial` status instead of hallucinating downstream synthesis.
4. **Paper Screening Agent** — Applies year-range and keyword relevance criteria transparently.
5. **PDF Processing Agent** — Summarizes full-text vs metadata-only corpus coverage and RAG chunks.
6. **Research Summarization Agent** — Extracts structured objectives, methods, datasets, findings, limitations, and future work (skips cleanly if no LLM key is set).
7. **Methodology Analysis Agent** — Aggregates unique methods and datasets.
8. **Comparison Agent** — Produces a side-by-side structured matrix.
9. **Research Gap Discovery Agent** — Suggests categorized gaps anchored to retrieved passages (never declared proven novel).
10. **Research Question Agent** — Drafts RQs and objectives from gap suggestions.
11. **Citation Verification Agent** — Checks DOI/author/year completeness and text overlap.
12. **Literature Review Agent** — Drafts a structured review referencing only retrieved papers.
13. **Quality Reviewer Agent** — Checks structure, word count, and unlinked citations.
14. **Report Generation Agent (Human Gate)** — Holds status at `awaiting_approval` until a human reviews and approves conclusions.
