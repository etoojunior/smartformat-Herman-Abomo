"""Limites et sauvegarde contrôlée des fichiers utilisateurs."""

import os
from fastapi import HTTPException, UploadFile

MAX_DOCUMENT_SIZE = 50 * 1024 * 1024  # 50 Mo
CHUNK_SIZE = 1024 * 1024  # 1 Mo


async def save_upload_file_with_limit(file: UploadFile, destination_path: str, max_size: int = MAX_DOCUMENT_SIZE) -> int:
    """Sauvegarde un UploadFile sans dépasser max_size.

    Retourne la taille écrite. Supprime le fichier partiel si la limite est
    dépassée.
    """
    total = 0
    try:
        with open(destination_path, "wb") as buffer:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_size:
                    raise HTTPException(status_code=413, detail="Le fichier ne doit pas dépasser 50 Mo.")
                buffer.write(chunk)
        try:
            await file.seek(0)
        except Exception:
            pass
        return total
    except HTTPException:
        try:
            if os.path.exists(destination_path):
                os.remove(destination_path)
        finally:
            raise
