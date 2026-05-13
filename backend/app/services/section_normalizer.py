import unicodedata
import re

MAPPING = {
    "introduction generale": "introduction_generale",
    "conclusion generale": "conclusion_generale",
    "revue de la litterature": "revue_litterature",
    "revue de litterature": "revue_litterature",
    "revue litterature": "revue_litterature",
    "materiel et methodes": "materiel_methodes",
    "resultats et discussion": "resultats_discussion",
    "presentation de l entreprise": "presentation_entreprise",
    "presentation de l'entreprise": "presentation_entreprise",
    "difficultes rencontrees": "difficultes_rencontrees",
    "analyse des besoins": "analyse_besoins",
    "tests et resultats": "tests_resultats",
    "references bibliographiques": "references_bibliographiques",
    "formule d appel": "formule_appel",
    "formule d'appel": "formule_appel",
    "formule de politesse": "formule_politesse",
    "pieces jointes": "pieces_jointes",
}

def normalize_key(key: str) -> str:
    # Remove accents
    nfkd = unicodedata.normalize('NFKD', key.strip().lower())
    no_accents = "".join([c for c in nfkd if not unicodedata.combining(c)])
    
    if no_accents in MAPPING:
        return MAPPING[no_accents]
    
    # Generic normalization if not in mapping
    clean = re.sub(r'[^a-z0-9]+', '_', no_accents)
    return clean.strip('_')

def normalize_sections(sections_content: dict) -> dict:
    """
    Convert readable section keys from AI (e.g. 'Matériel et Méthodes')
    to expected snake_case keys (e.g. 'materiel_methodes').
    """
    if not isinstance(sections_content, dict):
        return sections_content

    normalized = {}
    for key, content in sections_content.items():
        normalized[normalize_key(key)] = content
    return normalized
