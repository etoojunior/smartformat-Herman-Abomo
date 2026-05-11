from fastapi import APIRouter
from pydantic import BaseModel
from app.services.section_service import split_text_by_sections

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

    return {
        "sections_content": result
    }