from fastapi import APIRouter, UploadFile, File
import shutil
import os

from app.utils.file_utils import extract_text
from app.services.ai_service import detect_document_type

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
    doc_type = detect_document_type(text[:2000])

    # preview
    preview = text[:500]

    return {
        "filename": file.filename,
        "document_type": doc_type,
        "text_length": len(text),
        "preview": preview
    }