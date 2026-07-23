"""Routes historique.

Règle produit SmartFormat :
- l'historique global est réservé aux administrateurs ;
- les utilisateurs simples ne voient pas l'activité des autres comptes ;
- les notifications restent gérées séparément dans notification_routes.py.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.dependencies.auth import require_admin
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.schemas.activity_log import ActivityLogOut

router = APIRouter(prefix="/history", tags=["History"])


def _serialize_log(log: ActivityLog) -> dict:
    user = getattr(log, "user", None)
    return {
        "id": log.id,
        "user_id": log.user_id,
        "user_full_name": getattr(user, "full_name", None),
        "user_email": getattr(user, "email", None),
        "action": log.action,
        "target_type": log.target_type,
        "target_id": log.target_id,
        "details": log.details,
        "ip_address": log.ip_address,
        "created_at": log.created_at,
    }


@router.get("", response_model=list[ActivityLogOut])
@router.get("/admin", response_model=list[ActivityLogOut])
def list_global_history(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=250, ge=1, le=1000),
):
    """Historique global, accessible uniquement aux administrateurs."""
    logs = (
        db.query(ActivityLog)
        .options(joinedload(ActivityLog.user))
        .order_by(ActivityLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_serialize_log(log) for log in logs]
