"""Backend-side document session store for SmartFormat.

The frontend should not be the single source of truth for the uploaded DOCX.
/process stores the original file path and registries server-side, then /generate
can retrieve them using document_session_id.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

SESSION_DIR = Path("uploads") / "_sessions"
SESSION_DIR.mkdir(parents=True, exist_ok=True)


def _safe_id(value: str) -> str:
    return "".join(ch for ch in str(value or "") if ch.isalnum() or ch in {"-", "_"})


def create_document_session(
    *,
    source_file_path: str,
    document_type: str,
    filename: str | None = None,
    meta: Optional[dict[str, Any]] = None,
) -> str:
    session_id = uuid.uuid4().hex
    payload = {
        "document_session_id": session_id,
        "source_file_path": os.path.abspath(source_file_path),
        "document_type": document_type,
        "filename": filename or os.path.basename(source_file_path),
        "meta": meta or {},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    save_document_session(session_id, payload)
    return session_id


def save_document_session(session_id: str, payload: dict[str, Any]) -> None:
    sid = _safe_id(session_id)
    if not sid:
        raise ValueError("Invalid document_session_id")
    path = SESSION_DIR / f"{sid}.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def get_document_session(session_id: str | None) -> Optional[dict[str, Any]]:
    sid = _safe_id(session_id or "")
    if not sid:
        return None
    path = SESSION_DIR / f"{sid}.json"
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        return None
    return data if isinstance(data, dict) else None
