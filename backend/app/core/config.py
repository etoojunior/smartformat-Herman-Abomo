"""Configuration centrale SmartFormat.

Ce fichier prépare l'auth sans toucher au moteur DOCX.
Les valeurs peuvent être surchargées via le fichier .env.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import List

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Paramètres applicatifs simples, lus depuis l'environnement."""

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./smartformat.db")
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY",
        "change_this_secret_key_before_production",
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
    )
    ADMIN_EMAILS_RAW: str = os.getenv("ADMIN_EMAILS", "")

    @property
    def ADMIN_EMAILS(self) -> List[str]:
        return [
            email.strip().lower()
            for email in self.ADMIN_EMAILS_RAW.split(",")
            if email.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
