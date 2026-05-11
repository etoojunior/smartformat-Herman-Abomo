"""
Service d'extraction des informations de couverture depuis un document.
Utilise l'IA Groq pour trouver les infos déjà présentes.
"""

from app.services.ai_service import ask_ai
from app.chartes.forms import FORMS
import json


def extract_cover_info(text: str, doc_type: str) -> dict:
    """
    Extrait les infos de couverture déjà présentes dans le texte.
    Retourne un dict avec les champs trouvés.
    """

    if doc_type not in FORMS:
        return {}

    # Liste des champs à chercher
    fields_to_find = []
    for field in FORMS[doc_type]["fields"]:
        if field["name"] != "membres":  # Membres traité à part
            fields_to_find.append(field["name"])

    fields_str = ", ".join(fields_to_find)

    system_prompt = f"""
Tu es un assistant spécialisé dans l'extraction d'informations de documents académiques.

Document de type : {doc_type}

Ta tâche : extraire les métadonnées de couverture suivantes si elles sont présentes dans le texte :
{fields_str}

Règles :
- Cherche dans les 2000 premiers caractères (zone de couverture)
- Si une information est trouvée, retourne-la telle quelle
- Si une information n'est PAS trouvée, mets la valeur null
- Pour le champ "membres", cherche les noms d'étudiants/auteurs (peut être une liste)
- Retourne UNIQUEMENT un objet JSON valide, sans commentaire, sans markdown
- Exemple de format attendu : {{"etudiant": "Jean", "matricule": "22U001", "titre": null}}
"""

    # Analyser seulement les 3000 premiers caractères (zone cover)
    preview = text[:3000]
    response = ask_ai(system_prompt, preview)

    try:
        # Nettoyer la réponse
        import re
        match = re.search(r'\{.*\}', response, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return {}
    except:
        return {}


def get_missing_fields(doc_type: str, found_info: dict) -> list:
    """
    Compare les champs requis avec les champs trouvés.
    Retourne uniquement les champs manquants.
    """

    if doc_type not in FORMS:
        return []

    form = FORMS[doc_type]
    missing = []

    for field in form["fields"]:
        field_name = field["name"]
        value = found_info.get(field_name)

        # Si le champ est requis et absent ou vide
        if field.get("required", False):
            if value is None or value == "":
                missing.append(field_info(field, value))

    return missing


def field_info(field: dict, current_value=None) -> dict:
    """Formate un champ pour le frontend."""
    info = {
        "name": field["name"],
        "label": field["label"],
        "type": field["type"],
        "required": field.get("required", False),
        "current_value": current_value,
    }

    if "placeholder" in field:
        info["placeholder"] = field["placeholder"]
    if "options" in field:
        info["options"] = field["options"]
    if "fields" in field:
        info["fields"] = field["fields"]

    return info