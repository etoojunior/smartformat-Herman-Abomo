from fastapi import APIRouter, UploadFile, File
import shutil
import os

from app.utils.file_utils import extract_text
from app.services.ai_service import detect_document_type
from app.services.cover_extractor import extract_cover_info, get_missing_fields
from app.chartes.structure import STRUCTURE

router = APIRouter()

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    # sauvegarder le fichier
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # extraire texte
    text = extract_text(file_path)


    # detect type
    doc_type = detect_document_type(text[:2000]).strip().lower()
    
    TYPE_MAPPING = {
        "rapport":       "rapport_stage",
        "these":         "memoire",
        "compte_rendu":  "expose",
        "lettre":        "demande",
    }
    doc_type = TYPE_MAPPING.get(doc_type, doc_type)

    if doc_type not in STRUCTURE:
        doc_type = "memoire"

    # preview
    preview = text[:500]

    # Extraire les métadonnées déjà présentes dans le document via IA
    extracted_meta = extract_cover_info(text, doc_type)

    # Comparer avec les champs requis → retourner le formulaire des champs manquants
    missing_fields = get_missing_fields(doc_type, extracted_meta)

    return {
        "filename": file.filename,
        "document_type": doc_type,
        "text_length": len(text),
        "preview": preview,
        "extracted_meta": extracted_meta,
        "missing_fields": missing_fields,
        "raw_text": text
    }