from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.docx.generator import generate_docx
from app.services.document_service import register_generated_document
from app.services.document_session_store import get_document_session
from app.services.history_service import create_activity_log
from app.services.notification_service import create_notification
from app.services.rewrite_service import improve_document_sections
from app.services.section_normalizer import normalize_sections


router = APIRouter(tags=["generate"])


# =========================================================
# REQUEST MODEL
# =========================================================

class GenerateRequest(BaseModel):
    document_type: Literal[
        "memoire",
        "rapport_stage",
        "rapport_projet",
        "expose",
        "demande",
    ]

    meta: dict
    sections_content: dict

    filename: Optional[str] = "document"
    source_file_path: Optional[str] = None
    file_path: Optional[str] = None
    document_session_id: Optional[str] = None

    # Optionnel : false par défaut pour ne pas modifier les rendus stables
    # si le frontend ne demande pas explicitement la correction IA.
    enable_ai_correction: Optional[bool] = False
    enable_ai_rewrite: Optional[bool] = False
    improve_text: Optional[bool] = False
    correction_mode: Optional[str] = "light"


def _truthy(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "oui", "on"}
    return bool(value)


def _safe_filename(filename: str | None) -> str:
    safe_filename = (
        (filename or "document")
        .replace("/", "_")
        .replace("\\", "_")
        .strip()
    )
    return safe_filename or "document"


# =========================================================
# GENERATE DOCUMENT
# =========================================================

@router.post("/generate")
def generate_document(
    payload: GenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Génère un DOCX stable et l'attache au compte connecté.

    Important :
    - pas de correcteur orthographique automatique ;
    - pas de correction mot par mot ;
    - le moteur DOCX reçoit les mêmes données qu'avant ;
    - après génération réussie, on enregistre le document, une notification
      et une entrée d'historique admin.
    """

    started_at = time.perf_counter()

    try:
        # =================================================
        # BUILD DATA
        # =================================================
        # Une seule normalisation défensive des clés avant le moteur DOCX
        # (synonymes FR/EN → snake_case charte, fusion si collision).
        sections_content = normalize_sections(dict(payload.sections_content))

        meta_options = {}
        if isinstance(payload.meta, dict):
            for key in ("options", "format_options", "settings", "preferences"):
                if isinstance(payload.meta.get(key), dict):
                    meta_options.update(payload.meta.get(key) or {})

        use_ai_correction = any(_truthy(value) for value in (
            payload.enable_ai_correction,
            payload.enable_ai_rewrite,
            payload.improve_text,
            meta_options.get("enable_ai_correction"),
            meta_options.get("enable_ai_rewrite"),
            meta_options.get("improve_text"),
            meta_options.get("correct_spelling"),
            meta_options.get("rewrite"),
        ))

        correction_mode = (
            payload.correction_mode
            or meta_options.get("correction_mode")
            or meta_options.get("ai_mode")
            or "light"
        )

        if use_ai_correction:
            try:
                print("[AI] Correction/reformulation légère activée avant génération DOCX")
                sections_content = improve_document_sections(
                    sections_content,
                    force=True,
                    correction_mode=correction_mode,
                )
            except Exception as ai_error:
                # Sécurité : l'IA ne doit jamais bloquer la génération.
                print(f"[AI] Correction ignorée après erreur : {ai_error}")

        # Backend source of truth: /process stores the uploaded DOCX under
        # document_session_id. The frontend may still send source_file_path for
        # backward compatibility, but it is no longer the only memory of the file.
        session = get_document_session(payload.document_session_id)
        session_source_path = None
        if session:
            session_source_path = session.get("source_file_path")
            session_doc_type = session.get("document_type")
            if session_doc_type and session_doc_type != payload.document_type:
                raise HTTPException(
                    status_code=422,
                    detail="Le type envoyé à la génération ne correspond pas au type validé pendant l'analyse.",
                )

        source_path = session_source_path or payload.source_file_path or payload.file_path

        data = {
            "document_type": payload.document_type,
            "meta": payload.meta,
            "sections_content": sections_content,
            "source_file_path": source_path,
            "document_session_id": payload.document_session_id,
        }

        # =================================================
        # SAFE FILENAME
        # =================================================
        safe_filename = _safe_filename(payload.filename)
        output_filename = f"{safe_filename}.docx"

        # =================================================
        # GENERATE DOCX
        # =================================================
        output_path = generate_docx(data, output_filename)

        # =================================================
        # CHECK FILE EXISTS
        # =================================================
        if not os.path.exists(output_path):
            raise HTTPException(
                status_code=500,
                detail="Le fichier Word n'a pas été généré.",
            )

        processing_time = time.perf_counter() - started_at

        # =================================================
        # TRACKING (NON BLOQUANT)
        # =================================================
        # La génération DOCX est prioritaire : documents, notifications et
        # historique ne doivent jamais casser le fichier Word.
        document = None
        try:
            document = register_generated_document(
                db,
                user_id=current_user.id,
                original_filename=Path(source_path).name if source_path else None,
                generated_filename=output_filename,
                doc_type=payload.document_type,
                input_path=source_path,
                output_docx_path=output_path,
                processing_time=processing_time,
            )
        except Exception as tracking_error:
            print(f"[TRACKING] Document non enregistré : {tracking_error}")

        if document is not None:
            try:
                create_notification(
                    db,
                    user_id=current_user.id,
                    title="Document généré",
                    message=f"Votre document {output_filename} est prêt.",
                    type="success",
                    action_type="document_generated",
                    document_id=document.id,
                )
            except Exception as notification_error:
                print(f"[TRACKING] Notification ignorée : {notification_error}")

            try:
                create_activity_log(
                    db,
                    user_id=current_user.id,
                    action="document_generated",
                    target_type="document",
                    target_id=document.id,
                    details=f"{payload.document_type} · {output_filename}",
                )
            except Exception as history_error:
                print(f"[TRACKING] Historique ignoré : {history_error}")

        headers = {
            "Content-Disposition": f"attachment; filename={output_filename}",
            "X-Generation-Duration": f"{processing_time:.3f}",
        }
        if document is not None:
            headers["X-Document-Id"] = str(document.id)

        # =================================================
        # RETURN FILE
        # =================================================
        return FileResponse(
            path=output_path,
            filename=output_filename,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
            headers=headers,
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )
