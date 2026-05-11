from fastapi import APIRouter
from pydantic import BaseModel

from app.models.request_models import (
    FormatRequest,
    TextRequest,
    TranslateRequest
)

from app.services.ai_service import (
    format_text,
    summarize_text,
    paraphrase_text,
    correct_text,
    translate_text,
    detect_document_type,
    detect_sections
)

router = APIRouter()


@router.post("/format")
def format_document(request: FormatRequest):

    result = format_text(request.text, request.document_type.value)

    return {
        "formatted_text": result
    }

@router.post("/summarize")
def summarize_document(request: TextRequest):

    result = summarize_text(request.text)

    return {
        "summary": result
    }


@router.post("/paraphrase")
def paraphrase(request: TextRequest):

    result = paraphrase_text(request.text)

    return {
        "paraphrased_text": result
    }


@router.post("/correct")
def correct(request: TextRequest):

    result = correct_text(request.text)

    return {
        "corrected_text": result
    }


@router.post("/translate")
def translate(request: TranslateRequest):

    result = translate_text(request.text, request.target_language)

    return {
        "translation": result
    }


@router.post("/detect_document_type")
def detect_document(request: TextRequest):

    result = detect_document_type(request.text)

    return {
        "type_document": result
    }

@router.post("/detect_sections")
def detect_sections_route(request: TextRequest):

    result = detect_sections(request.text)

    return {
        "sections": result
    }