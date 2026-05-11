from fastapi import APIRouter
from app.models.request import TextRequest
from app.services.ai_service import detect_sections

router = APIRouter()


@router.post("/detect_sections")
def detect_document_sections(request: TextRequest):

    text = request.text

    sections = detect_sections(text)

    return {
        "sections": sections
    }