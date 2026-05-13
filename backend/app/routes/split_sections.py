from fastapi import APIRouter
from pydantic import BaseModel
from app.services.section_service import split_text_by_sections
from app.services.section_normalizer import normalize_sections

router = APIRouter()

class SplitRequest(BaseModel):
    text: str
    sections: list

@router.post("/split_sections")
def split_sections(request: SplitRequest):

    result = split_text_by_sections(
        request.text,
        request.sections
    )
    
    normalized_result = normalize_sections(result)

    return {
        "sections_content": normalized_result
    }