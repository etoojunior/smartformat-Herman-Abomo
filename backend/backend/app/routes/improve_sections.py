from fastapi import APIRouter
from pydantic import BaseModel
from app.services.rewrite_service import improve_document_sections

router = APIRouter()


class ImproveRequest(BaseModel):
    sections_content: dict


@router.post("/improve_sections")
def improve_sections(request: ImproveRequest):

    improved = improve_document_sections(
        request.sections_content
    )

    return {
        "improved_sections": improved
    }