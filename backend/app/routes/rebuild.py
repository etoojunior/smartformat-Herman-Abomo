from fastapi import APIRouter
from app.services.rebuild_service import rebuild_document
# Modifiez cette ligne :
from app.models.request_models import ImproveRequest

router = APIRouter()

@router.post("/rebuild_document")
def rebuild(request: ImproveRequest):

    document = rebuild_document(request.sections_content)

    return {
        "document": document
    }