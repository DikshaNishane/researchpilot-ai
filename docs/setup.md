# Setup & Deployment Guide

## Windows Local Development
1. Install Python 3.12+ (or 3.14) and Node.js 20+.
2. Copy `.env.example` to `.env` and optionally configure `GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`.
3. Backend:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
4. Frontend:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
5. Open `http://localhost:5173`.

## Production Deployment (Docker Compose)
```bash
docker compose up --build -d
```
Ensure `SECRET_KEY`, `POSTGRES_PASSWORD`, and your LLM API key are set via secure environment injection.
