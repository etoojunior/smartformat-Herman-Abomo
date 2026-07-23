"""Connexion base de données SmartFormat.

SQLite est utilisé par défaut pour garder le projet portable.
"""

from __future__ import annotations

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    future=True,
)

Base = declarative_base()


def get_db():
    """Dépendance FastAPI pour ouvrir/fermer une session DB."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_user_profile_columns() -> None:
    """Ajoute les colonnes profil si la base SQLite existait déjà.

    SQLAlchemy create_all crée les nouvelles tables, mais ne modifie pas une table
    users déjà existante. Cette petite migration défensive évite de supprimer la DB.
    """
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("users")}
    columns_to_add = {
        "phone": "VARCHAR(50)",
        "bio": "VARCHAR(500)",
        "institution": "VARCHAR(255)",
        "department": "VARCHAR(255)",
        "city": "VARCHAR(120)",
        "country": "VARCHAR(120)",
        "avatar_url": "VARCHAR(500)",
    }

    with engine.begin() as connection:
        for column_name, ddl_type in columns_to_add.items():
            if column_name not in existing_columns:
                connection.execute(
                    text(f"ALTER TABLE users ADD COLUMN {column_name} {ddl_type}")
                )


def init_db() -> None:
    """Crée les tables si elles n'existent pas encore.

    Importer les modèles ici garantit que SQLAlchemy les connaît avant create_all.
    """
    from app.models import activity_log, document, notification, user  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_user_profile_columns()
