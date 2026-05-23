import unicodedata
import re

MAPPING = {
    "introduction generale": "introduction_generale",
    "conclusion generale": "conclusion_generale",

    "revue de la litterature": "revue_litterature",
    "revue de litterature": "revue_litterature",
    "revue litterature": "revue_litterature",
    "literature review": "revue_litterature",

    "materiel et methodes": "materiel_methodes",
    "materiels et methodes": "materiel_methodes",
    "methodologie": "materiel_methodes",
    "methodes": "materiel_methodes",
    "methodology": "materiel_methodes",

    "resultats et discussion": "resultats_discussion",
    "resultats discussion": "resultats_discussion",
    "results and discussion": "resultats_discussion",

    "presentation de l entreprise": "presentation_entreprise",
    "presentation de l'entreprise": "presentation_entreprise",

    "difficultes rencontrees": "difficultes_rencontrees",

    "analyse des besoins": "analyse_besoins",

    "tests et resultats": "tests_resultats",

    "references bibliographiques": "references_bibliographiques",
    "liste de references": "references_bibliographiques",
    "liste des references": "references_bibliographiques",
    "bibliographie": "references_bibliographiques",
    "references": "references_bibliographiques",
    "bibliography": "references_bibliographiques",

    "formule d appel": "formule_appel",
    "formule d'appel": "formule_appel",

    "formule de politesse": "formule_politesse",

    "pieces jointes": "pieces_jointes",
}


def normalize_key(key: str) -> str:

    # Remove accents
    nfkd = unicodedata.normalize(
        'NFKD',
        key.strip().lower()
    )

    no_accents = "".join([
        c for c in nfkd
        if not unicodedata.combining(c)
    ])

    # Normalize spaces
    no_accents = re.sub(r'\s+', ' ', no_accents).strip()

    if no_accents in MAPPING:
        return MAPPING[no_accents]

    # Generic normalization if not in mapping
    clean = re.sub(r'[^a-z0-9]+', '_', no_accents)

    return clean.strip('_')


def normalize_sections(sections_content: dict) -> dict:
    """
    Convert readable section keys vers les clés snake_case
    attendues par le moteur DOCX.
    """

    if not isinstance(sections_content, dict):
        return sections_content

    normalized = {}

    for key, content in sections_content.items():

        nk = normalize_key(str(key))

        if nk not in normalized:
            normalized[nk] = content
            continue

        prev = normalized[nk]

        # Fusion propre des chaînes
        if isinstance(prev, str) and isinstance(content, str):

            p = prev.strip()
            c = content.strip()

            if not c or c == p:
                continue

            normalized[nk] = (
                f"{p}\n\n{c}"
                if p else c
            )

        elif content not in (None, "", []):
            normalized[nk] = content

    return normalized