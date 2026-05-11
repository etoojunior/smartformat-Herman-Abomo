from fastapi import APIRouter
from pydantic import BaseModel
from app.services.restructure_service import restructure_document

router = APIRouter()


class RestructureRequest(BaseModel):
    text: str


@router.post("/restructure_document")
def restructure(req: RestructureRequest):

    result = restructure_document(req.text)

    return result