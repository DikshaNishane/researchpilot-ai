# Contributing to ResearchPilot AI

Thank you for your interest in improving ResearchPilot AI.

1. Fork the repository and create a feature branch (`git checkout -b feat/your-feature`).
2. Never commit `.env` files, API keys, uploaded PDFs, or SQLite databases.
3. Preserve modularity (`backend/app/{api,core,models,schemas,services,agents,workflows,rag,integrations}`).
4. Never introduce hardcoded fake papers, fake metrics, or fabricated citations.
5. Add automated tests for new endpoints or UI workflows, and confirm `pytest` and `npm test` + `npm run build` pass before opening a Pull Request.
