from fastapi import APIRouter
from pydantic import BaseModel
from app.services.rewrite_service import improve_document_sections

router = APIRouter()


class ImproveRequest(BaseModel):
    sections_content: dict
    # Endpoint explicite : par défaut, il applique vraiment la correction IA.
    force_ai: bool = True
    # Sécurité : correction légère uniquement. Toute autre valeur reste traitée en mode léger.
    correction_mode: str = "light"


@router.post("/improve_sections")
def improve_sections(request: ImproveRequest):

    improved = improve_document_sections(
        request.sections_content,
        force=request.force_ai,
        correction_mode=request.correction_mode,
    )

    return {
        "improved_sections": improved
    }