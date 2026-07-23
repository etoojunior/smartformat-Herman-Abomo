"""
POST /api/process — workflow non destructif SmartFormat.

Règle finale : le type de document vient uniquement du choix utilisateur
validé côté front. Le moteur ne détecte plus le type et ne décide de rien.
/process garde le fichier source côté backend et retourne document_session_id.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
import os

from app.services.structural_parser import parse_document
from app.utils.file_utils import extract_text
from app.services.cover_extractor import (
    extract_cover_info,
    get_missing_fields,
    get_recommended_missing_fields,
)
from app.services.restructure_service import non_destructive_restructure
from app.chartes.structure import STRUCTURE
from app.utils.upload_limits import save_upload_file_with_limit
from app.services.document_session_store import create_document_session

router = APIRouter(tags=["process"])

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

TYPE_MAPPING = {
    "rapport": "rapport_stage",
    "stage": "rapport_stage",
    "these": "memoire",
    "thèse": "memoire",
    "compte_rendu": "expose",
    "compte-rendu": "expose",
    "exposé": "expose",
    "projet": "rapport_projet",
    "rapport projet": "rapport_projet",
    "rapport de projet": "rapport_projet",
    "rapport stage": "rapport_stage",
    "rapport de stage": "rapport_stage",
    "lettre": "demande",
}


def _resolve_user_document_type(value: Optional[str]) -> str:
    raw = (value or "").strip().lower()
    if not raw:
        raise HTTPException(
            status_code=422,
            detail="Le type de document est obligatoire. Choisissez : expose, rapport_stage, rapport_projet ou memoire.",
        )
    doc_type = TYPE_MAPPING.get(raw, raw)
    if doc_type not in STRUCTURE:
        raise HTTPException(
            status_code=422,
            detail=f"Type de document non supporté : {value}",
        )
    return doc_type


@router.post("/process")
async def process_document(
    file: UploadFile = File(...),
    document_type: Optional[str] = Form(None),
):
    """
    Workflow complet en un seul appel — non-destructif :
    1. Sauvegarde + parsing structurel
    2. Type utilisateur prioritaire, sinon détection prudente
    3. Extraction métadonnées cover
    4. Champs manquants obligatoires + recommandés
    5. Restructuration non-destructive
    """

    safe_name = (file.filename or "document").replace("..", "_").replace("/", "_")
    file_path = os.path.join(UPLOAD_FOLDER, safe_name)

    try:
        await save_upload_file_with_limit(file, file_path)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur sauvegarde : {e}")

    ext = os.path.splitext(file_path)[-1].lower()

    try:
        if ext == ".docx":
            doc_model = parse_document(file_path)
            text = doc_model.full_text
            sections_count = sum(
                1 for b in doc_model.blocks
                if b.heading_score >= 4.5 and b.block_type == "paragraph"
            )
        else:
            text = extract_text(file_path)
            doc_model = None
            sections_count = 0
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le fichier : {e}")

    if not text or not text.strip():
        raise HTTPException(status_code=422, detail="Le fichier est vide ou illisible.")

    # Le moteur ne détecte plus le type : le choix validé côté front est obligatoire.
    doc_type = _resolve_user_document_type(document_type)
    detection_source = "user_validated"
    detection_confidence = 1.0
    needs_type_confirmation = False

    try:
        document_session_id = create_document_session(
            source_file_path=file_path,
            document_type=doc_type,
            filename=file.filename,
            meta={"original_filename": file.filename},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur session document : {e}")

    try:
        extracted_meta = extract_cover_info(text, doc_type)
    except Exception:
        extracted_meta = {}

    try:
        missing_fields = get_missing_fields(doc_type, extracted_meta)
    except Exception:
        missing_fields = []

    try:
        recommended_missing_fields = get_recommended_missing_fields(doc_type, extracted_meta)
    except Exception:
        recommended_missing_fields = []

    try:
        if doc_model and doc_model.blocks:
            sections_content = non_destructive_restructure(
                doc_model=doc_model,
                doc_type=doc_type,
            )
        else:
            sections_content = non_destructive_restructure(
                text=text,
                doc_type=doc_type,
            )
    except Exception:
        sections_content = {}

    # Le frontend dépend de ces sections pour continuer le workflow.
    # Sans ce champ, /upload redirige vers /analyze puis /analyze renvoie
    # immédiatement vers /upload parce qu'il ne trouve aucune section.
    if not isinstance(sections_content, dict):
        sections_content = {}

    sections_count = len([
        v for v in sections_content.values()
        if isinstance(v, str) and v.strip()
    ]) or sections_count

    return {
        "document_type": doc_type,
        "detection_source": detection_source,
        "detection_confidence": detection_confidence,
        "needs_type_confirmation": needs_type_confirmation,
        "extracted_meta": extracted_meta,
        "missing_fields": missing_fields,
        "recommended_missing_fields": recommended_missing_fields,
        "ready_to_generate": len(missing_fields) == 0,
        "filename": file.filename,
        "file_path": file_path,
        "source_file_path": file_path,
        "document_session_id": document_session_id,
        "text_length": len(text),
        "sections_count": sections_count,
        "sections_content": sections_content,
        "sections": list(sections_content.keys()),
        "preview": text[:500],
    }
