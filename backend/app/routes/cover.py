"""
Routes cover :
- POST /api/cover/missing-fields  — champs manquants depuis données extraites
- POST /api/cover/analyze         — NOUVEAU : analyse dédiée de la couverture
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.cover_extractor import get_missing_fields, extract_cover_info
from app.chartes.forms import FORMS
from app.models.request_models import MissingFieldsRequest
import shutil, os

router = APIRouter(tags=["cover"])

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@router.post("/cover/missing-fields")
def missing_fields(request: MissingFieldsRequest):
    """
    Analyse les données déjà extraites et retourne les champs manquants.
    """
    doc_type = request.document_type

    if doc_type not in FORMS:
        return {
            "error": f"Type non supporté : {doc_type}",
            "supported_types": list(FORMS.keys())
        }

    found = request.extracted_data
    missing = get_missing_fields(doc_type, found)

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


@router.post("/cover/analyze")
async def analyze_cover(file: UploadFile = File(...)):
    """
    ÉTAPE DÉDIÉE : Analyse uniquement la couverture du document.
    Lit les pages 1-2 pour :
    - Détecter la présence d'une cover académique
    - Extraire les métadonnées disponibles
    - Identifier les champs manquants
    - Détecter le type de document

    CAS 1 : Vraie cover présente → conserver telle quelle
    CAS 2 : Infos listées sans mise en forme → extraire et générer cover
    CAS 3 : Infos absentes/incomplètes → déclencher formulaire dynamique
    """
    allowed_ext = {'.docx', '.pdf', '.txt', '.doc'}
    ext = os.path.splitext(file.filename or '')[-1].lower()
    if ext not in allowed_ext:
        raise HTTPException(
            status_code=400,
            detail=f"Format non supporté. Extensions acceptées : {', '.join(allowed_ext)}"
        )

    safe_name = (file.filename or 'document').replace('..', '_').replace('/', '_')
    file_path = os.path.join(UPLOAD_FOLDER, f"cover_analysis_{safe_name}")

    try:
        with open(file_path, 'wb') as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur sauvegarde : {e}")

    try:
        if ext == '.docx':
            from app.services.structural_parser import parse_document
            doc_model = parse_document(file_path)
            full_text = doc_model.full_text
        else:
            from app.utils.file_utils import extract_text
            full_text = extract_text(file_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le fichier : {e}")

    if not full_text or not full_text.strip():
        raise HTTPException(status_code=422, detail="Le fichier est vide ou illisible.")

    # Analyser uniquement les 3000 premiers caractères (zone cover)
    cover_zone = full_text[:3000]

    # Détecter le type de document
    from app.services.ai_service import detect_document_type
    from app.chartes.structure import STRUCTURE
    TYPE_MAPPING = {
        "rapport": "rapport_stage",
        "these": "memoire",
        "compte_rendu": "expose",
        "lettre": "demande",
        "rapport_stage": "rapport_stage",
        "rapport_projet": "rapport_projet",
        "memoire": "memoire",
        "expose": "expose",
        "demande": "demande",
    }
    try:
        raw_type = detect_document_type(cover_zone).strip().lower()
        doc_type = TYPE_MAPPING.get(raw_type, raw_type)
        if doc_type not in STRUCTURE:
            doc_type = 'memoire'
        type_confidence = "high" if raw_type in TYPE_MAPPING else "low"
    except Exception:
        doc_type = 'memoire'
        type_confidence = "low"

    # Détecter le type de cover (CAS 1, 2, ou 3)
    cover_case = _detect_cover_case(cover_zone)

    # Extraire les métadonnées de couverture
    try:
        extracted_meta = extract_cover_info(cover_zone, doc_type)
    except Exception:
        extracted_meta = {}

    # Calculer les champs manquants
    try:
        missing_fields = get_missing_fields(doc_type, extracted_meta)
    except Exception:
        missing_fields = []

    found_clean = {k: v for k, v in extracted_meta.items() if v is not None and v != ""}

    return {
        "success": True,
        "document_type": doc_type,
        "type_confidence": type_confidence,
        "cover_case": cover_case,
        "cover_case_description": _cover_case_description(cover_case),
        "extracted_meta": found_clean,
        "missing_fields": missing_fields,
        "missing_count": len(missing_fields),
        "ready_to_generate": len(missing_fields) == 0,
        "preview": cover_zone[:500],
    }


def _detect_cover_case(cover_text: str) -> int:
    """
    Détecte le cas cover :
    1 = Vraie cover académique (mise en forme, logos, tableau cover)
    2 = Infos listées sans mise en forme (métadonnées brutes)
    3 = Informations absentes ou très incomplètes
    """
    text_lower = cover_text.lower()

    # Indicateurs d'une vraie cover structurée
    structured_indicators = [
        'université', 'university', 'faculté', 'faculty',
        'département', 'department', 'mémoire', 'rapport',
        'présenté par', 'submitted by', 'encadreur', 'directeur',
        'année académique', 'academic year',
    ]

    found_count = sum(1 for ind in structured_indicators if ind in text_lower)

    # Vérifier s'il y a de la structure (lignes courtes, infos séparées)
    lines = [l.strip() for l in cover_text.split('\n') if l.strip()]
    short_lines = sum(1 for l in lines[:30] if len(l) < 60)

    if found_count >= 4 and short_lines >= 5:
        return 1  # Vraie cover bien structurée

    if found_count >= 2:
        return 2  # Informations présentes mais pas de vraie mise en forme

    return 3  # Informations absentes ou très incomplètes


def _cover_case_description(case: int) -> str:
    descriptions = {
        1: "Couverture académique complète détectée — sera conservée intégralement",
        2: "Métadonnées détectées sans mise en forme — une couverture sera générée",
        3: "Informations de couverture manquantes — formulaire de saisie requis",
    }
    return descriptions.get(case, "Analyse indéterminée")
