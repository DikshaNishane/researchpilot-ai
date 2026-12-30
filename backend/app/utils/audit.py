from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.user import APIUsageLog, AuditLog

# Conservative indicative pricing (USD per 1M tokens) for budget estimation only.
_COST_PER_1M: Dict[str, tuple[float, float]] = {
    "gemini": (0.10, 0.40),
    "groq": (0.59, 0.79),
    "openrouter": (0.20, 0.60),
}


def estimate_llm_cost_usd(provider: str, prompt_tokens: int, completion_tokens: int) -> float:
    inp, out = _COST_PER_1M.get((provider or "").lower(), (0.20, 0.60))
    return round((prompt_tokens * inp + completion_tokens * out) / 1_000_000, 6)


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    user_id: Optional[str] = None,
    resource_id: Optional[str] = None,
    outcome: str = "success",
    client_ip: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Persist immutable governance/security event (never include secrets, passwords, or raw PDFs)."""
    try:
        db.add(
            AuditLog(
                user_id=user_id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                outcome=outcome,
                client_ip=client_ip,
                metadata_json=metadata or {},
            )
        )
        db.commit()
    except Exception:
        db.rollback()


def record_api_usage(
    db: Session,
    *,
    provider: str,
    model_name: str,
    operation: str = "generate",
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    total_tokens: int = 0,
    latency_ms: int = 0,
    status: str = "success",
    error_code: Optional[str] = None,
    user_id: Optional[str] = None,
    project_id: Optional[str] = None,
    run_id: Optional[str] = None,
) -> None:
    try:
        cost = estimate_llm_cost_usd(provider, prompt_tokens, completion_tokens)
        db.add(
            APIUsageLog(
                user_id=user_id,
                project_id=project_id,
                run_id=run_id,
                provider=provider,
                model_name=model_name,
                operation=operation,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens or (prompt_tokens + completion_tokens),
                estimated_cost_usd=cost,
                latency_ms=latency_ms,
                status=status,
                error_code=error_code,
            )
        )
        db.commit()
    except Exception:
        db.rollback()


def get_monthly_spend_usd(db: Session, user_id: Optional[str] = None) -> float:
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    q = db.query(func.coalesce(func.sum(APIUsageLog.estimated_cost_usd), 0.0)).filter(
        APIUsageLog.created_at >= month_start
    )
    if user_id:
        q = q.filter(APIUsageLog.user_id == user_id)
    return float(q.scalar() or 0.0)
