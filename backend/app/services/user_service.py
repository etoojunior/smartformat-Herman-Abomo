"""Service utilisateur/profil."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.models.user import User


def get_user(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.lower().strip()).first()


def list_users(db: Session) -> list[User]:
    return db.query(User).order_by(User.created_at.desc()).all()


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def update_profile(
    db: Session,
    user: User,
    full_name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    bio: str | None = None,
    institution: str | None = None,
    department: str | None = None,
    city: str | None = None,
    country: str | None = None,
) -> User:
    """Met à jour le profil utilisateur sans toucher au moteur documentaire."""

    if full_name is not None:
        cleaned_name = full_name.strip()
        if cleaned_name:
            user.full_name = cleaned_name

    if email is not None:
        user.email = email.lower().strip()

    for field_name, value in {
        "phone": phone,
        "bio": bio,
        "institution": institution,
        "department": department,
        "city": city,
        "country": country,
    }.items():
        if value is not None:
            setattr(user, field_name, _clean_optional_text(value))

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_avatar(db: Session, user: User, avatar_url: str | None) -> User:
    user.avatar_url = avatar_url
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> bool:
    if not verify_password(current_password, user.password_hash):
        return False
    user.password_hash = get_password_hash(new_password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return True


def set_user_active_status(db: Session, user: User, is_active: bool) -> User:
    user.is_active = is_active
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
