from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import ActivityLog


def log_activity(
    db: Session,
    *,
    user_id: str,
    action: str,
    entity_type: str,
    message: str,
    project_id: Optional[str] = None,
    entity_id: Optional[str] = None,
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        project_id=project_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        message=message,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
