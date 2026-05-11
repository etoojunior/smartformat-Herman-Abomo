from pydantic import BaseModel
from app.models.document_types import DocumentType
from typing import Dict, Any


class FormatRequest(BaseModel):
    text: str
    document_type: DocumentType


class TextRequest(BaseModel):
    text: str


class TranslateRequest(BaseModel):
    text: str
    target_language: str


class ImproveRequest(BaseModel):
    sections_content: Dict[str, str]


class MissingFieldsRequest(BaseModel):
    document_type: str
    extracted_data: Dict[str, Any]