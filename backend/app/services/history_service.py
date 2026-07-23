"""Service historique d'activité.

Les logs sont destinés à la traçabilité admin. Les routes publiques ne doivent
jamais renvoyer l'historique global à un utilisateur simple.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog


def create_activity_log(
    db: Session,
    action: str,
    user_id: int | None = None,
    target_type: str | None = None,
    target_id: str | int | None = None,
    details: str | None = None,
    ip_address: str | None = None,
) -> ActivityLog:
    """Crée une entrée d'historique sans modifier le coeur documentaire."""
    log = ActivityLog(
        user_id=user_id,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        details=details,
        ip_address=ip_address,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_admin_activity_logs(db: Session, limit: int = 250) -> list[ActivityLog]:
    """Retourne l'historique global, réservé aux administrateurs."""
    safe_limit = max(1, min(int(limit or 250), 1000))
    return (
        db.query(ActivityLog)
        .order_by(ActivityLog.created_at.desc())
        .limit(safe_limit)
        .all()
    )


def list_user_activity_logs(db: Session, user_id: int, limit: int = 100) -> list[ActivityLog]:
    """Historique personnel, à utiliser seulement si l'UI en a besoin plus tard."""
    safe_limit = max(1, min(int(limit or 100), 500))
    return (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(safe_limit)
        .all()
    )
