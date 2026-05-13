"""
POST /api/process

Endpoint orchestrateur du workflow principal SmartFormat.

Prend un fichier en entrée (DOCX, PDF, TXT) et retourne en un seul appel :
  - le type de document détecté
  - les métadonnées extraites par l'IA (nom, matricule, encadreur, etc.)
  - le formulaire des champs manquants à afficher à l'utilisateur
  - les sections restructurées (prêtes pour /api/generate)
  - un flag ready_to_generate

N'importe quel service appelé ici existe déjà — ce fichier n'est qu'un orchestrateur.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
import shutil
import os

from app.utils.file_utils import extract_text
from app.services.ai_service import detect_document_type
from app.services.cover_extractor import extract_cover_info, get_missing_fields
from app.services.restructure_service import restructure_document
from app.chartes.structure import STRUCTURE

router = APIRouter(tags=["process"])

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# =========================================================
# HELPERS
# =========================================================

def _split_meta_and_sections(doc_type: str, sections_content: dict) -> tuple[dict, dict]:
    """
    Sépare sections_content en deux parties :
      - meta_keys  : champs de couverture (page_garde + pre non-texte)
      - body_keys  : sections du corps du document

    La structure officielle est dans chartes/structure.py.
    """
    structure = STRUCTURE.get(doc_type, {})

    # Les clés "pre" sont des éléments de couverture / pages préliminaires
    pre_keys = set(structure.get("pre", []))

    meta_section = {}
    body_section = {}

    for key, value in sections_content.items():
        if key in pre_keys:
            meta_section[key] = value
        else:
            body_section[key] = value

    return meta_section, body_section


# =========================================================
# PROCESS ENDPOINT
# =========================================================

@router.post("/process")
async def process_document(file: UploadFile = File(...)):
    """
    Workflow complet en un seul appel :
    1. Sauvegarde + extraction du texte
    2. Détection du type de document
    3. Extraction des métadonnées existantes via IA
    4. Détection des champs manquants → formulaire à afficher
    5. Restructuration des sections du document
    6. Retourne tout en un seul objet cohérent
    """

    # =================================================
    # ÉTAPE 1 — Sauvegarde et extraction du texte
    # =================================================

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        text = extract_text(file_path)

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Impossible de lire le fichier : {str(e)}"
        )

    if not text or not text.strip():
        raise HTTPException(
            status_code=422,
            detail="Le fichier est vide ou illisible."
        )

    # =================================================
    # ÉTAPE 2 — Détection du type de document
    # =================================================

    try:
        doc_type = detect_document_type(text[:2000]).strip().lower()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur détection type document : {str(e)}"
        )

    TYPE_MAPPING = {
        "rapport":       "rapport_stage",
        "these":         "memoire",
        "compte_rendu":  "expose",
        "lettre":        "demande",
    }
    doc_type = TYPE_MAPPING.get(doc_type, doc_type)

    # Sécurité : fallback si type inconnu
    if doc_type not in STRUCTURE:
        doc_type = "memoire"

    # =================================================
    # ÉTAPE 3 — Extraction des métadonnées via IA
    # (nom, matricule, encadreur, université, etc.)
    # =================================================

    try:
        extracted_meta = extract_cover_info(text, doc_type)
    except Exception:
        extracted_meta = {}

    # =================================================
    # ÉTAPE 4 — Champs manquants → formulaire frontend
    # Retourne la liste des champs requis non trouvés
    # selon le type de document (parmi les 5 supportés :
    # expose, memoire, rapport_stage, rapport_projet, demande)
    # =================================================

    try:
        missing_fields = get_missing_fields(doc_type, extracted_meta)
    except Exception:
        missing_fields = []

    # =================================================
    # ÉTAPE 5 — Restructuration des sections du document
    # =================================================

    try:
        restructured = restructure_document(text)
        sections_content = restructured.get("sections_content", {})
    except Exception as e:
        # Ne pas bloquer si la restructuration échoue
        sections_content = {}

    # =================================================
    # ÉTAPE 6 — Construction de la réponse finale
    # =================================================

    # Le document est prêt à générer si aucun champ requis ne manque
    ready_to_generate = len(missing_fields) == 0

    return {
        # Type de document détecté
        "document_type": doc_type,

        # Infos trouvées dans le document par l'IA
        # Ex: {"etudiant": "MBOUMBA Jean", "matricule": "22U001", "annee_academique": null}
        "extracted_meta": extracted_meta,

        # Formulaire des champs manquants à afficher à l'utilisateur
        # Chaque champ a : name, label, type, required, placeholder, options (si select)
        # Dépend du type de document (les 5 types ont des champs différents)
        "missing_fields": missing_fields,

        # Sections du corps restructurées par l'IA
        # Prêtes à être passées à POST /api/generate
        "sections_content": sections_content,

        # True si tous les champs requis sont présents → peut générer directement
        # False si missing_fields non vide → afficher le formulaire d'abord
        "ready_to_generate": ready_to_generate,

        # Métadonnées utiles
        "filename": file.filename,
        "text_length": len(text),
        "preview": text[:500],
    }
