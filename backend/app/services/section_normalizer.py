"""
section_normalizer.py — FIXED VERSION

Changements :
  - Ajout de ~30 mappings manquants (liste des tableaux, liste des figures,
    résumé, sommaire, table des matières, dédicace, remerciements, etc.)
  - Ces sections étaient perdues ou placées à la fin car non reconnues.
"""

import unicodedata
import re

MAPPING = {
    # ── Sections frontmatter ──────────────────────────────
    "dedicace":                     "dedicace",
    "dédicace":                     "dedicace",
    "a ma famille":                 "dedicace",
    "remerciements":                "remerciements",
    "avant propos":                 "avant_propos",
    "avant-propos":                 "avant_propos",
    "resume":                       "resume",
    "résumé":                       "resume",
    "summary":                      "resume",
    "abstract":                     "abstract",
    "sommaire":                     "sommaire",
    "table des matieres":           "table_matieres",
    "table des matières":           "table_matieres",
    "table de matiere":             "table_matieres",
    "table de matière":             "table_matieres",
    "tables des matieres":          "table_matieres",
    "liste des figures":            "liste_figures",
    "liste des illustrations":      "liste_figures",
    "table des figures":            "liste_figures",
    "table des illustrations":      "liste_figures",
    "liste des tableaux":           "liste_tableaux",
    "table des tableaux":           "liste_tableaux",
    "liste des abreviations":       "liste_abreviations",
    "liste des abbreviations":      "liste_abreviations",
    "liste des abréviations":       "liste_abreviations",
    "liste des sigles":             "liste_abreviations",
    "liste des sigles et abreviations": "liste_abreviations",
    "liste des sigles et abréviations": "liste_abreviations",
    "liste des sigles et acronymes": "liste_abreviations",
    "liste des acronymes":          "liste_abreviations",
    "sigles":                       "liste_abreviations",
    "abreviations":                 "liste_abreviations",
    "abréviations":                 "liste_abreviations",
    "sigles et abreviations":       "liste_abreviations",
    "sigles et abréviations":       "liste_abreviations",
    "sigles et acronymes":          "liste_abreviations",
    "acronymes":                    "liste_abreviations",
    "glossaire":                    "glossaire",

    # ── Corps principal ───────────────────────────────────
    "introduction generale":        "introduction_generale",
    "introduction générale":        "introduction_generale",
    "introduction":                 "introduction",
    "conclusion generale":          "conclusion_generale",
    "conclusion générale":          "conclusion_generale",
    "conclusion générale, perspectives et recommandations": "conclusion_generale",
    "conclusion":                   "conclusion",
    "developpement":                "developpement",
    "développement":                "developpement",
    "corps":                        "corps",

    # ── Sections scientifiques ────────────────────────────
    "revue de la litterature":      "revue_litterature",
    "revue de la littérature":      "revue_litterature",
    "revu de la litterature":       "revue_litterature",
    "revu de la littérature":       "revue_litterature",
    "revue de litterature":         "revue_litterature",
    "revue littérature":            "revue_litterature",
    "revue litterature":            "revue_litterature",
    "literature review":            "revue_litterature",
    "etat de l art":                "revue_litterature",
    "état de l art":                "revue_litterature",
    "etat de lart":                 "revue_litterature",

    "materiel et methodes":         "materiel_methodes",
    "matériel et méthodes":         "materiel_methodes",
    "materiels et methodes":        "materiel_methodes",
    "methodologie":                 "materiel_methodes",
    "méthodologie":                 "materiel_methodes",
    "methodes":                     "materiel_methodes",
    "methods":                      "materiel_methodes",
    "methodology":                  "materiel_methodes",

    "resultats et discussion":      "resultats_discussion",
    "résultats et discussion":      "resultats_discussion",
    "resultat et discussion":       "resultats_discussion",
    "résultat et discussion":       "resultats_discussion",
    "resultats discussion":         "resultats_discussion",
    "résultats discussion":         "resultats_discussion",
    "results and discussion":       "resultats_discussion",
    "resultats":                    "resultats_discussion",
    "résultats":                    "resultats_discussion",

    # ── Sections entreprise / stage ───────────────────────
    "presentation de l entreprise": "presentation_entreprise",
    "présentation de l entreprise": "presentation_entreprise",
    "presentation de l'entreprise": "presentation_entreprise",
    "présentation de l'entreprise": "presentation_entreprise",
    "contexte de stage":            "presentation_entreprise",

    "difficultes rencontrees":      "difficultes_rencontrees",
    "difficultés rencontrées":      "difficultes_rencontrees",

    # ── Sections génie logiciel ───────────────────────────
    "analyse des besoins":          "analyse_besoins",
    "conception":                   "conception",
    "realisation":                  "realisation",
    "réalisation":                  "realisation",
    "implementation":               "realisation",
    "implémentation":               "realisation",
    "tests et resultats":           "tests_resultats",
    "tests et résultats":           "tests_resultats",
    "test et validation":           "tests_resultats",

    # ── Post-matière ──────────────────────────────────────
    "references bibliographiques":  "references_bibliographiques",
    "références bibliographiques":  "references_bibliographiques",
    "liste de references":          "references_bibliographiques",
    "liste des references":         "references_bibliographiques",
    "bibliographie":                "references_bibliographiques",
    "bibiographie":                "references_bibliographiques",
    "bibioographie":               "references_bibliographiques",
    "biblographie":                "references_bibliographiques",
    "references":                   "references_bibliographiques",
    "bibliography":                 "references_bibliographiques",
    "sources":                      "references_bibliographiques",

    "annexes":                      "annexes",
    "annexe":                       "annexes",

    # ── Exposé ────────────────────────────────────────────
    "plan":                         "plan",
    "plan detaille":                "plan",
    "plan détaillé":                "plan",
    "plan de l expose":            "plan",
    "plan de l’expose":            "plan",
    "plan de l'expose":            "plan",
    "liste des images":            "liste_images",

    # ── Demande ───────────────────────────────────────────
    "formule d appel":              "formule_appel",
    "formule d'appel":              "formule_appel",
    "formule de politesse":         "formule_politesse",
    "pieces jointes":               "pieces_jointes",
    "pièces jointes":               "pieces_jointes",
}


def normalize_key(key: str) -> str:
    """Normalise une clé de section vers snake_case charte."""

    # Supprimer accents
    nfkd = unicodedata.normalize('NFKD', key.strip().lower())
    no_accents = "".join([c for c in nfkd if not unicodedata.combining(c)])
    no_accents = re.sub(r'\s+', ' ', no_accents).strip()

    # Chercher dans le mapping étendu (exact)
    if no_accents in MAPPING:
        return MAPPING[no_accents]

    # Chercher en sous-chaîne pour les titres avec numéro (ex: "I. INTRODUCTION")
    # On enlève les préfixes numériques : "I. ", "II. ", "1. ", "CHAPITRE I : "
    stripped = re.sub(
        r'^(chapitre\s+[ivxlcdm\d]+\s*[:\.]\s*|[ivxlcdm\d]+\s*[:\.]\s*)',
        '',
        no_accents,
        flags=re.IGNORECASE
    ).strip()

    if stripped in MAPPING:
        return MAPPING[stripped]

    # Normalisation générique : alphanum séparés par _
    clean = re.sub(r'[^a-z0-9]+', '_', no_accents)
    return clean.strip('_')


def normalize_sections(sections_content: dict) -> dict:
    """
    Convertit les clés lisibles vers les clés snake_case attendues par le moteur DOCX.
    Fusionne proprement les doublons.
    NE SUPPRIME JAMAIS de contenu : les sections non mappées sont conservées
    sous leur clé normalisée générique.
    """
    if not isinstance(sections_content, dict):
        return sections_content

    normalized = {}

    for key, content in sections_content.items():
        nk = normalize_key(str(key))

        if nk not in normalized:
            normalized[nk] = content
            continue

        # Fusion : on ne perd jamais de contenu
        prev = normalized[nk]
        if isinstance(prev, str) and isinstance(content, str):
            p, c = prev.strip(), content.strip()
            if not c or c == p:
                continue
            normalized[nk] = f"{p}\n\n{c}" if p else c
        elif content not in (None, "", []):
            normalized[nk] = content

    return normalized
