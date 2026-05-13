from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, Literal

from app.services.docx.generator import generate_docx
from app.services.section_normalizer import normalize_sections

import os


router = APIRouter(tags=["generate"])


# =========================================================
# REQUEST MODEL
# =========================================================

class GenerateRequest(BaseModel):

    document_type: Literal[
        "memoire",
        "rapport_stage",
        "rapport_projet",
        "expose",
        "demande",
    ]

    meta: dict

    sections_content: dict

    filename: Optional[str] = "document"


# =========================================================
# GENERATE DOCUMENT
# =========================================================

@router.post("/generate")
def generate_document(request: GenerateRequest):

    try:

        # =================================================
        # BUILD DATA
        # =================================================
        # Une seule normalisation défensive des clés avant le moteur DOCX
        # (synonymes FR/EN → snake_case charte, fusion si collision).
        sections_content = normalize_sections(dict(request.sections_content))

        data = {
            "document_type": request.document_type,
            "meta": request.meta,
            "sections_content": sections_content,
        }

        # =================================================
        # SAFE FILENAME
        # =================================================

        safe_filename = (
            request.filename
            .replace("/", "_")
            .replace("\\", "_")
            .strip()
        )

        if not safe_filename:
            safe_filename = "document"

        output_filename = f"{safe_filename}.docx"

        # =================================================
        # GENERATE DOCX
        # =================================================

        output_path = generate_docx(
            data,
            output_filename,
        )

        # =================================================
        # CHECK FILE EXISTS
        # =================================================

        if not os.path.exists(output_path):

            raise HTTPException(
                status_code=500,
                detail="Le fichier Word n'a pas été généré.",
            )

        # =================================================
        # RETURN FILE
        # =================================================

        return FileResponse(
            path=output_path,
            filename=output_filename,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
            headers={
                "Content-Disposition":
                f"attachment; filename={output_filename}"
            }
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )