from fastapi import APIRouter
from app.services.cover_extractor import get_missing_fields
from app.chartes.forms import FORMS
from app.models.request_models import MissingFieldsRequest

router = APIRouter(tags=["cover"])


@router.post("/cover/missing-fields")
def missing_fields(request: MissingFieldsRequest):
    """
    Analyse les données déjà extraites et retourne
    uniquement les champs manquants.
    """

    doc_type = request.document_type

    if doc_type not in FORMS:
        return {
            "error": f"Type non supporté : {doc_type}",
            "supported_types": list(FORMS.keys())
        }

    # Infos déjà extraites
    found = request.extracted_data

    # Champs manquants
    missing = get_missing_fields(doc_type, found)

    # Nettoyage affichage
    found_clean = {
        k: v for k, v in found.items()
        if v is not None and v != ""
    }

    return {
        "success": True,
        "document_type": doc_type,
        "title": FORMS[doc_type]["title"],
        "found": found_clean,
        "missing_fields": missing,
        "missing_count": len(missing),
        "message": (
            "Toutes les infos de couverture sont présentes ✅"
            if len(missing) == 0
            else f"{len(missing)} champ(s) à remplir"
        )
    }