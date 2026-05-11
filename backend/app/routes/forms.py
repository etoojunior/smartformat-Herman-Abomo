from fastapi import APIRouter, HTTPException
from app.chartes.forms import FORMS

router = APIRouter(tags=["forms"])


@router.get("/forms/types")
def list_types():
    """
    Retourne tous les types de documents disponibles.
    """

    return {
        "success": True,
        "count": len(FORMS),
        "types": [
            {
                "id": k,
                "name": v["title"]
            }
            for k, v in FORMS.items()
        ]
    }


@router.get("/forms/{doc_type}")
def get_form(doc_type: str):
    """
    Retourne la structure dynamique du formulaire
    selon le type de document.
    """

    if doc_type not in FORMS:

        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": f"Type de document inconnu : {doc_type}",
                "available_types": list(FORMS.keys())
            }
        )

    form = FORMS[doc_type]

    return {
        "success": True,
        "document_type": doc_type,
        "title": form["title"],
        "total_fields": len(form["fields"]),
        "fields": form["fields"]
    }