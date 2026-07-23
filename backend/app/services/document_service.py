"""Service documents/historique utilisateur."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.user import User


def list_user_documents(db: Session, user: User) -> list[Document]:
    """Retourne uniquement les documents du compte connecté."""
    return (
        db.query(Document)
        .filter(Document.deleted_at.is_(None), Document.user_id == user.id)
        .order_by(Document.created_at.desc())
        .all()
    )


def get_document_for_user(db: Session, document_id: int, user: User) -> Document | None:
    """Retourne un document seulement s'il appartient à l'utilisateur connecté."""
    return (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.deleted_at.is_(None),
            Document.user_id == user.id,
        )
        .first()
    )


def soft_delete_document(db: Session, document: Document) -> Document:
    document.status = "deleted"
    document.deleted_at = datetime.utcnow()
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def register_generated_document(
    db: Session,
    user_id: int,
    original_filename: str | None,
    generated_filename: str | None,
    doc_type: str | None,
    input_path: str | None,
    output_docx_path: str | None,
    output_pdf_path: str | None = None,
    processing_time: float | None = None,
) -> Document:
    document = Document(
        user_id=user_id,
        original_filename=original_filename,
        generated_filename=generated_filename,
        doc_type=doc_type,
        status="completed",
        input_path=input_path,
        output_docx_path=output_docx_path,
        output_pdf_path=output_pdf_path,
        processing_time=processing_time,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document
