from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.api import analysis, auth, intelligence, papers, projects, samples_and_copilot, workflows
from app.core.config import settings
from app.core.database import init_db
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger
from app.core.rate_limit import RateLimitMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s (%s)", settings.app_name, settings.app_env)
    settings.validate_production_security()
    init_db()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    # Clean up any orphaned running/queued workflow runs left by an abrupt restart
    try:
        from app.core.database import SessionLocal
        from app.models.analysis import AgentWorkflowRun
        db = SessionLocal()
        stale = db.query(AgentWorkflowRun).filter(AgentWorkflowRun.status.in_(["running", "queued"])).all()
        for r in stale:
            r.status = "failed"
            r.error_message = "Interrupted by server restart. Please re-run the pipeline."
        if stale:
            db.commit()
            logger.info("Cleaned %d orphaned workflow run(s).", len(stale))
        db.close()
    except Exception:
        pass
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description=(
        "A Multi-Agent Research Intelligence Platform for Automated Literature Review, "
        "Evidence Synthesis, and Research Gap Discovery."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    max_requests=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)

register_exception_handlers(app)

prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(projects.router, prefix=prefix)
app.include_router(papers.router, prefix=prefix)
app.include_router(workflows.router, prefix=prefix)
app.include_router(analysis.router, prefix=prefix)
app.include_router(intelligence.router, prefix=prefix)
app.include_router(samples_and_copilot.router, prefix=prefix)


@app.api_route("/health", methods=["GET", "HEAD"], tags=["System"])
@app.api_route(f"{prefix}/health", methods=["GET", "HEAD"], tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": "1.0.0",
        "llm_configured": settings.is_llm_configured(),
        "active_llm_provider": settings.get_active_llm_provider(),
    }


@app.api_route("/ping", methods=["GET", "HEAD"], tags=["System"])
def uptime_ping():
    """Lightweight keep-alive endpoint for UptimeRobot / cron-job.org / GitHub Actions."""
    return {"status": "alive"}


@app.get(f"{prefix}/system/status", tags=["System"])
def system_status():
    return {
        "llm_configured": settings.is_llm_configured(),
        "active_llm_provider": settings.get_active_llm_provider(),
        "configured_llm_providers": settings.get_configured_llm_providers(),
        "supported_academic_sources": ["openalex", "crossref", "arxiv", "semanticscholar"],
        "supported_llm_providers": ["gemini", "groq", "openrouter"],
        "max_upload_mb": settings.max_upload_mb,
        "monthly_api_budget_usd": settings.monthly_api_budget_usd,
        "database_dialect": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
        "credentials_present": settings.get_credential_presence(),
    }
