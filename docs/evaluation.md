# Evaluation & Limitations

## Testing Strategy
- **Unit & Integration (Mocked)**: Backend `pytest` suite tests authentication, user isolation, OpenAlex/Crossref/arXiv adapters, prompt-injection sanitization, PDF extraction & duplicate detection, hybrid RAG retrieval, LangGraph conditional routing without an LLM key, citation verification, analytics, and PDF/DOCX/BibTeX/RIS/CSV exports.
- **Frontend**: Vitest + React Testing Library verify Landing Page rendering, interactive walkthrough chapter switching, and Zod login form validation.
- **Live Integration**: With network access and an LLM key configured, the same adapters and provider classes execute live requests against OpenAlex, Crossref, arXiv, and Gemini/Groq/OpenRouter.

## Known Limitations
- **Gap Novelty**: Suggestions reflect only retrieved sources, publication year filters, and extracted text; they cannot establish global academic novelty.
- **Claim Overlap Heuristic**: Citation claim checks combine metadata completeness with lexical token overlap and should be paired with human scholarly judgment.
- **Embedding Fallback**: Offline local development defaults to a 256-dim deterministic hashed lexical/bigram vector (`local-hashed-tfidf`) until a neural embedding key is provided.
- **Scanned PDFs**: Image-only PDFs are flagged `needs_ocr=True`; Tesseract OCR integration can be enabled when installed.
