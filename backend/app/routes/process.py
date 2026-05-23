"""
POST /api/process

Endpoint orchestrateur du workflow principal SmartFormat.
Pipeline non-destructif — source unique de vérité.
CORRIGÉ : retourne type_confidence pour confirmation utilisateur.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
import shutil
import os

from app.services.structural_parser import parse_document, extract_sections_from_model
from app.utils.file_utils import extract_text
from app.services.ai_service import detect_document_type
from app.services.cover_extractor import extract_cover_info, get_missing_fields
from app.services.restructure_service import non_destructive_restructure
from app.chartes.structure import STRUCTURE

router = APIRouter(tags=["process"])

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

TYPE_MAPPING = {
    "rapport":       "rapport_stage",
    "these":         "memoire",
    "compte_rendu":  "expose",
    "lettre":        "demande",
    "rapport_stage": "rapport_stage",
    "rapport_projet": "rapport_projet",
    "memoire":       "memoire",
    "expose":        "expose",
    "demande":       "demande",
}

DOC_TYPE_LABELS = {
    "memoire":        "Mémoire de Master",
    "rapport_stage":  "Rapport de Stage (PFE)",
    "rapport_projet": "Rapport de Projet",
    "expose":         "Exposé Académique",
    "demande":        "Demande Administrative",
}


@router.post("/process")
async def process_document(file: UploadFile = File(...)):
    """
    Workflow complet en un seul appel — non-destructif :
    1. Sauvegarde + parsing structurel (préserve tableaux/images/styles)
    2. Détection du type via IA (sur texte enrichi)
    3. Extraction des métadonnées de couverture
    4. Détection des champs manquants
    5. Restructuration non-destructive des sections
    6. Retourne tout + type_confidence pour confirmation utilisateur
    """

    # ── Étape 1 : Sauvegarde ──────────────────────────────
    safe_name = (file.filename or 'document').replace('..', '_').replace('/', '_')
    file_path = os.path.join(UPLOAD_FOLDER, safe_name)

    try:
        with open(file_path, 'wb') as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur sauvegarde : {e}")

    # ── Étape 2 : Parsing structurel ──────────────────────
    ext = os.path.splitext(file_path)[-1].lower()

    try:
        if ext == '.docx':
            doc_model = parse_document(file_path)
            text = doc_model.full_text
            sections_count = sum(
                1 for b in doc_model.blocks
                if b.heading_score >= 4.5 and b.block_type == 'paragraph'
            )
        else:
            text = extract_text(file_path)
            doc_model = None
            sections_count = 0
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le fichier : {e}")

    if not text or not text.strip():
        raise HTTPException(status_code=422, detail="Le fichier est vide ou illisible.")

    # ── Étape 3 : Détection du type de document ──────────
    raw_type = "memoire"
    doc_type = "memoire"
    type_confidence = "low"

    try:
        raw_type = detect_document_type(text[:2000]).strip().lower()
        doc_type = TYPE_MAPPING.get(raw_type, raw_type)

        if doc_type not in STRUCTURE:
            doc_type = 'memoire'
            type_confidence = "low"
        else:
            # Confidence haute si le type est directement reconnu
            type_confidence = "high" if raw_type in TYPE_MAPPING else "medium"
    except Exception:
        doc_type = 'memoire'
        type_confidence = "low"

    # ── Étape 4 : Extraction des métadonnées de couverture ──
    try:
        extracted_meta = extract_cover_info(text, doc_type)
    except Exception:
        extracted_meta = {}

    # ── Étape 5 : Champs manquants ────────────────────────
    try:
        missing_fields = get_missing_fields(doc_type, extracted_meta)
    except Exception:
        missing_fields = []

    # ── Étape 6 : Restructuration non-destructive ─────────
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

    # ── Étape 7 : Construction de la réponse ─────────────
    ready_to_generate = len(missing_fields) == 0

    return {
        "document_type": doc_type,
        "document_type_label": DOC_TYPE_LABELS.get(doc_type, doc_type),
        "type_confidence": type_confidence,
        "available_types": [
            {"id": k, "label": v}
            for k, v in DOC_TYPE_LABELS.items()
        ],
        "extracted_meta": extracted_meta,
        "missing_fields": missing_fields,
        "sections_content": sections_content,
        "ready_to_generate": ready_to_generate,
        "filename": file.filename,
        "file_path": file_path,
        "text_length": len(text),
        "sections_count": sections_count,
        "preview": text[:500],
    }
