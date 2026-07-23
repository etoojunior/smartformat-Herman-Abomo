"""Routes profil utilisateur."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import AuthMessage
from app.schemas.user import PasswordChange, ProfileUpdate, UserOut
from app.services.history_service import create_activity_log
from app.services.user_service import (
    change_password,
    get_user_by_email,
    update_avatar,
    update_profile,
)

router = APIRouter(prefix="/profile", tags=["Profile"])

AVATAR_DIR = Path("uploads") / "avatars"
MAX_AVATAR_SIZE = 3 * 1024 * 1024  # 3 Mo
ALLOWED_AVATAR_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _delete_local_avatar(avatar_url: str | None) -> None:
    """Supprime l'ancienne photo locale si elle appartient au dossier uploads/avatars."""
    if not avatar_url or not avatar_url.startswith("/uploads/avatars/"):
        return

    relative_path = avatar_url.lstrip("/").replace("/", os.sep)
    file_path = Path(relative_path)
    try:
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
    except OSError:
        # La suppression d'un ancien fichier ne doit jamais bloquer le profil.
        pass


@router.get("", response_model=UserOut)
@router.get("/me", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    """Retourne le profil complet de l'utilisateur connecté."""
    return current_user


@router.patch("", response_model=UserOut)
@router.patch("/me", response_model=UserOut)
def patch_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Met à jour les informations de profil sans modifier le moteur DOCX."""
    if payload.email and payload.email.lower().strip() != current_user.email:
        existing_user = get_user_by_email(db, payload.email)
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cette adresse email est déjà utilisée",
            )

    updated_user = update_profile(
        db,
        current_user,
        full_name=payload.full_name,
        email=str(payload.email) if payload.email else None,
        phone=payload.phone,
        bio=payload.bio,
        institution=payload.institution,
        department=payload.department,
        city=payload.city,
        country=payload.country,
    )
    create_activity_log(
        db,
        user_id=current_user.id,
        action="profile_updated",
        target_type="user",
        target_id=current_user.id,
        details="Mise à jour du profil utilisateur",
    )
    return updated_user


@router.post("/avatar", response_model=UserOut)
@router.post("/me/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload ou remplace la photo de profil de l'utilisateur connecté."""
    if file.content_type not in ALLOWED_AVATAR_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Format image non supporté. Formats acceptés : JPG, PNG, WEBP.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier image est vide.",
        )

    if len(content) > MAX_AVATAR_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="La photo de profil ne doit pas dépasser 3 Mo.",
        )

    AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    extension = ALLOWED_AVATAR_TYPES[file.content_type]
    filename = f"user_{current_user.id}_{uuid.uuid4().hex}{extension}"
    file_path = AVATAR_DIR / filename

    with file_path.open("wb") as output_file:
        output_file.write(content)

    _delete_local_avatar(current_user.avatar_url)

    avatar_url = f"/uploads/avatars/{filename}"
    updated_user = update_avatar(db, current_user, avatar_url)
    create_activity_log(
        db,
        user_id=current_user.id,
        action="avatar_uploaded",
        target_type="user",
        target_id=current_user.id,
        details="Photo de profil mise à jour",
    )
    return updated_user


@router.delete("/avatar", response_model=UserOut)
@router.delete("/me/avatar", response_model=UserOut)
def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Supprime la photo de profil de l'utilisateur connecté."""
    _delete_local_avatar(current_user.avatar_url)
    updated_user = update_avatar(db, current_user, None)
    create_activity_log(
        db,
        user_id=current_user.id,
        action="avatar_deleted",
        target_type="user",
        target_id=current_user.id,
        details="Photo de profil supprimée",
    )
    return updated_user


@router.patch("/password", response_model=AuthMessage)
@router.patch("/me/password", response_model=AuthMessage)
def patch_password(
    payload: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change le mot de passe de l'utilisateur connecté."""
    changed = change_password(db, current_user, payload.current_password, payload.new_password)
    if not changed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mot de passe actuel incorrect",
        )
    create_activity_log(
        db,
        user_id=current_user.id,
        action="password_changed",
        target_type="user",
        target_id=current_user.id,
        details="Mot de passe mis à jour",
    )
    return AuthMessage(message="Mot de passe mis à jour")
