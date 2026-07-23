"""Routes documents/historique utilisateur."""

from __future__ import annotations

import os
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import AuthMessage
from app.schemas.document import DocumentOut
from app.services.document_service import get_document_for_user, list_user_documents, soft_delete_document
from app.services.history_service import create_activity_log
from app.services.notification_service import create_notification

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=list[DocumentOut])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_user_documents(db, current_user)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = get_document_for_user(db, document_id, current_user)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable")
    return document


@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = get_document_for_user(db, document_id, current_user)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable")

    path = document.output_docx_path or document.output_pdf_path
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier indisponible")

    document.download_count += 1
    document.last_downloaded_at = datetime.utcnow()
    db.add(document)
    db.commit()

    create_activity_log(
        db,
        user_id=current_user.id,
        action="document_downloaded",
        target_type="document",
        target_id=document.id,
        details=document.generated_filename or document.original_filename,
    )

    create_notification(
        db,
        user_id=current_user.id,
        title="Document téléchargé",
        message=f"Vous avez téléchargé {document.generated_filename or 'un document'}.",
        type="info",
        action_type="document_downloaded",
        document_id=document.id,
    )
    return FileResponse(path, filename=document.generated_filename or os.path.basename(path))


@router.delete("/{document_id}", response_model=AuthMessage)
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = get_document_for_user(db, document_id, current_user)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable")

    soft_delete_document(db, document)
    create_activity_log(
        db,
        user_id=current_user.id,
        action="document_deleted",
        target_type="document",
        target_id=document.id,
        details=document.generated_filename or document.original_filename,
    )
    create_notification(
        db,
        user_id=current_user.id,
        title="Document supprimé",
        message="Le document a été retiré de votre historique.",
        type="warning",
        action_type="document_deleted",
        document_id=document.id,
    )
    return AuthMessage(message="Document supprimé de l’historique")
