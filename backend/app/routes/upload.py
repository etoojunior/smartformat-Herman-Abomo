"""
POST /api/upload

Endpoint d'upload : lit le fichier, analyse la structure, détecte le type,
extrait les métadonnées de couverture et retourne les champs manquants.
Utilise le StructuralParser — ne détruit jamais le contenu original.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
import os

from app.services.structural_parser import parse_document, extract_full_text
from app.services.ai_service import detect_document_type
from app.services.cover_extractor import extract_cover_info, get_missing_fields
from app.chartes.structure import STRUCTURE
from app.utils.upload_limits import save_upload_file_with_limit

router = APIRouter()

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Mapping des synonymes retournés par l'IA → clés officielles
TYPE_MAPPING = {
    "rapport":      "rapport_stage",
    "these":        "memoire",
    "compte_rendu": "expose",
    "lettre":       "demande",
    "rapport_stage": "rapport_stage",
    "rapport_projet": "rapport_projet",
    "memoire":      "memoire",
    "expose":       "expose",
    "demande":      "demande",
}


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Upload un document et retourne :
    - document_type  : type détecté
    - extracted_meta : métadonnées trouvées dans la couverture
    - missing_fields : champs requis manquants (à afficher dans le formulaire)
    - raw_text       : texte complet (paragraphes + tableaux)
    - preview        : extrait des 500 premiers caractères
    - file_path      : chemin du fichier sauvegardé (pour /api/generate)
    - sections_count : nombre de blocs titres détectés
    """

    # Valider l'extension
    allowed_ext = {'.docx', '.pdf', '.txt', '.doc'}
    ext = os.path.splitext(file.filename or '')[-1].lower()
    if ext not in allowed_ext:
        raise HTTPException(
            status_code=400,
            detail=f"Format non supporté. Extensions acceptées : {', '.join(allowed_ext)}"
        )

    # Sauvegarder le fichier
    safe_name = file.filename.replace('..', '_').replace('/', '_')
    file_path = os.path.join(UPLOAD_FOLDER, safe_name)

    try:
        await save_upload_file_with_limit(file, file_path)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur sauvegarde fichier : {e}")

    # Parser structurel (pour DOCX) ou extraction texte simple (autres formats)
    try:
        if ext == '.docx':
            from app.services.structural_parser import parse_document
            doc_model = parse_document(file_path)
            text = doc_model.full_text

            # Nombre de titres détectés
            sections_count = sum(
                1 for b in doc_model.blocks
                if b.heading_score >= 4.5 and b.block_type == 'paragraph'
            )
        else:
            from app.utils.file_utils import extract_text
            text = extract_text(file_path)
            sections_count = 0
            doc_model = None

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le fichier : {e}")

    if not text or not text.strip():
        raise HTTPException(status_code=422, detail="Le fichier est vide ou illisible.")

    # Détection du type de document
    try:
        raw_type = detect_document_type(text[:2000]).strip().lower()
        doc_type = TYPE_MAPPING.get(raw_type, raw_type)

        if doc_type not in STRUCTURE:
            doc_type = 'memoire'
    except Exception:
        doc_type = 'memoire'

    # Extraction des métadonnées de couverture
    try:
        extracted_meta = extract_cover_info(text, doc_type)
    except Exception:
        extracted_meta = {}

    # Calcul des champs manquants
    try:
        missing_fields = get_missing_fields(doc_type, extracted_meta)
    except Exception:
        missing_fields = []

    return {
        "filename": file.filename,
        "file_path": file_path,
        "document_type": doc_type,
        "text_length": len(text),
        "preview": text[:500],
        "raw_text": text,
        "extracted_meta": extracted_meta,
        "missing_fields": missing_fields,
        "sections_count": sections_count,
    }
