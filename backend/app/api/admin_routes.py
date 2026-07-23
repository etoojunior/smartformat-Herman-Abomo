"""Routes admin simples."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.dependencies.auth import require_admin
from app.models.activity_log import ActivityLog
from app.models.document import Document
from app.models.user import User
from app.schemas.activity_log import ActivityLogOut
from app.schemas.document import DocumentOut
from app.schemas.user import UserOut, UserStatusUpdate
from app.services.user_service import get_user, list_users, set_user_active_status

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserOut])
def admin_list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return list_users(db)


@router.get("/users/{user_id}", response_model=UserOut)
def admin_get_user(
    user_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    return user


@router.patch("/users/{user_id}/status", response_model=UserOut)
def admin_update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    return set_user_active_status(db, user, payload.is_active)


@router.get("/documents", response_model=list[DocumentOut])
def admin_list_documents(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(Document).order_by(Document.created_at.desc()).all()


@router.get("/stats")
def admin_stats(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return {
        "users": db.query(User).count(),
        "active_users": db.query(User).filter(User.is_active.is_(True)).count(),
        "documents": db.query(Document).count(),
        "completed_documents": db.query(Document).filter(Document.status == "completed").count(),
    }


@router.get("/activity-logs", response_model=list[ActivityLogOut])
def admin_activity_logs(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(ActivityLog)
        .options(joinedload(ActivityLog.user))
        .order_by(ActivityLog.created_at.desc())
        .limit(250)
        .all()
    )
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "user_full_name": log.user.full_name if log.user else None,
            "user_email": log.user.email if log.user else None,
            "action": log.action,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "details": log.details,
            "ip_address": log.ip_address,
            "created_at": log.created_at,
        }
        for log in logs
    ]
