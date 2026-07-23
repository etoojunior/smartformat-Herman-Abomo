"""Schémas documents/historique."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    original_filename: str | None = None
    generated_filename: str | None = None
    doc_type: str | None = None
    status: str
    processing_time: float | None = None
    download_count: int
    last_downloaded_at: datetime | None = None
    created_at: datetime
    deleted_at: datetime | None = None
