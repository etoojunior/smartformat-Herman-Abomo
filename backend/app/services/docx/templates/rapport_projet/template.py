# app/services/docx/templates/rapport_projet/template.py

from docx import Document
from ..shared.body_builder import build_body


def build_document(content, cover_data):
    doc = Document()

    build_cover(doc, cover_data)
    add_main_content(doc, content)

    return doc


def add_main_content(
    doc,
    content,
    meta=None,
    ordered_keys=None,
    source_file_path=None
):
    build_body(
        doc,
        content,
        doc_type="rapport_projet",
        ordered_keys=ordered_keys,
        source_file_path=source_file_path
    )