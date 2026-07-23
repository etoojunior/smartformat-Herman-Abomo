"""Service auth : création compte, login, token."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


def is_admin_email(email: str) -> bool:
    return normalize_email(email) in get_settings().ADMIN_EMAILS


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == normalize_email(email)).first()


def create_user(db: Session, full_name: str, email: str, password: str) -> User:
    normalized = normalize_email(email)
    admin = is_admin_email(normalized)
    user = User(
        full_name=full_name.strip(),
        email=normalized,
        password_hash=get_password_hash(password),
        role="admin" if admin else "user",
        plan="admin" if admin else "free",
        billing_exempt=admin,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def mark_login(db: Session, user: User) -> None:
    user.last_login_at = datetime.utcnow()
    db.add(user)
    db.commit()


def build_user_token(user: User) -> str:
    return create_access_token(
        subject=str(user.id),
        extra_data={"role": user.role, "email": user.email},
    )
