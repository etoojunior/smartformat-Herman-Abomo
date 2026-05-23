"""
Alias de compatibilité — certaines routes importent depuis app.models.request
alors que le fichier réel est app.models.request_models.
"""
from app.models.request_models import (
    FormatRequest,
    TextRequest,
    TranslateRequest,
    ImproveRequest,
    MissingFieldsRequest,
)

__all__ = [
    "FormatRequest",
    "TextRequest",
    "TranslateRequest",
    "ImproveRequest",
    "MissingFieldsRequest",
]
