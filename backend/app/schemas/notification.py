"""Schémas notifications."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    document_id: int | None = None
    title: str
    message: str
    type: str
    action_type: str | None = None
    is_read: bool
    created_at: datetime
    read_at: datetime | None = None


class NotificationReadResponse(BaseModel):
    message: str
