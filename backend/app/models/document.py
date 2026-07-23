"""Historique des documents générés."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)

    original_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    generated_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    doc_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="completed", nullable=False)

    input_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    output_docx_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    output_pdf_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    processing_time: Mapped[float | None] = mapped_column(Float, nullable=True)

    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_downloaded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user = relationship("User", back_populates="documents")
    notifications = relationship("Notification", back_populates="document")
