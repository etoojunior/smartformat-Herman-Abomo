"""
body_builder.py — moteur de corps DOCX fidèle au document utilisateur.

Règles :
- préserver l'ordre source ;
- ne pas inventer de section/contenu ;
- utiliser la charte pour la forme, pas pour remplacer les titres ;
- protéger pseudo-code, tableaux, figures, images, schémas, références ;
- harmoniser les titres selon le type de document.
"""

import re
import unicodedata

from ...managers.style_manager import add_heading, add_para
from ...managers.content_manager import ContentManager
from ...managers.content_analyzer import ContentAnalyzer
from app.services.protection_service import is_protected_section_title, is_technical_line
from app.services.heading_adapter import (
    extract_section_title_marker,
    normalize_chapter_heading,
    normalize_expose_h1,
    normalize_subheading,
    is_chapter_heading,
    to_roman,
    roman_to_int,
)

try:
    from app.services.ai_service import ask_ai
except Exception:
    ask_ai = None


DEFAULT_TITLES = {
    "introduction_generale": "INTRODUCTION GÉNÉRALE",
    "conclusion_generale": "CONCLUSION GÉNÉRALE",
    "introduction": "INTRODUCTION",
    "conclusion": "CONCLUSION",
    "references_bibliographiques": "RÉFÉRENCES BIBLIOGRAPHIQUES",
    "bibliographie": "BIBLIOGRAPHIE",
    "annexes": "ANNEXES",
    "revue_litterature": "REVUE DE LA LITTÉRATURE",
    "materiel_methodes": "MATÉRIEL ET MÉTHODES",
    "resultats_discussion": "RÉSULTATS ET DISCUSSION",
    "presentation_entreprise": "PRÉSENTATION DE L'ENTREPRISE",
    "difficultes_rencontrees": "DIFFICULTÉS RENCONTRÉES",
    "analyse_besoins": "ANALYSE DES BESOINS",
    "conception": "CONCEPTION",
    "realisation": "RÉALISATION",
    "tests_resultats": "TESTS ET RÉSULTATS",
}

NON_NUMBERED = {
    "introduction_generale",
    "conclusion_generale",
    "introduction",
    "conclusion",
    "developpement",
    "references_bibliographiques",
    "bibliographie",
    "annexes",
}

MAJOR_KEYS = {
    "dedicace",
    "remerciements",
    "avant_propos",
    "resume",
    "abstract",
    "sommaire",
    "table_matieres",
    "liste_figures",
    "liste_tableaux",
    "liste_abreviations",
    "glossaire",
    "introduction",
    "introduction_generale",
    "conclusion",
    "conclusion_generale",
    "references_bibliographiques",
    "bibliographie",
    "annexes",
    "revue_litterature",
    "materiel_methodes",
    "resultats_discussion",
    "presentation_entreprise",
    "difficultes_rencontrees",
    "analyse_besoins",
    "conception",
    "realisation",
    "tests_resultats",
}

ACADEMIC_TYPES = {"rapport_stage", "rapport_projet", "memoire", "expose"}
MANUAL_NAVIGATION_KEYS = {"sommaire", "table_matieres", "liste_figures", "liste_tableaux", "liste_images", "plan"}

# Politique de mise en page pour l'exposé :
# - la charte expose est légère ;
# - seules les vraies grandes zones partent sur une nouvelle page ;
# - les parties I-, II-, III- restent dans le corps de l'exposé, sans saut de page.
EXPOSE_PAGE_BREAK_KEYS = {
    "sommaire",
    "introduction",
    "conclusion",
    "references_bibliographiques",
    "bibliographie",
    "annexes",
}


def _strip_expose_leading_number(text):
    """Retire le préfixe I-/VII-/1. d'un titre d'exposé pour lire son rôle."""
    value = _clean_line(text).replace("**", "")
    value = re.sub(r"^\[H[123]\]", "", value).strip()
    value = re.sub(r"^([IVXLCDMivxlcdm]{1,8}|\d{1,2})\s*[-.\)]\s*", "", value).strip()
    value = re.sub(r"^([IVXLCDMivxlcdm]{1,8}|\d{1,2})\s+", "", value).strip()
    value = value.strip(" :-–—	")
    return value or str(text or "").strip().strip(" :-–—	")


def _is_expose_page_break_title(text):
    """Détermine si un titre d'exposé mérite une nouvelle page.

    I-, II-, III- restent internes. Mais VII- CONCLUSION,
    BIBLIOGRAPHIE, RÉFÉRENCES ou ANNEXES doivent partir sur page dédiée.
    """
    raw_norm = _normalize_match_text(text)
    stripped_norm = _normalize_match_text(_strip_expose_leading_number(text))
    norm = stripped_norm or raw_norm
    if not norm:
        return False
    return bool(
        re.match(r"^(sommaire|introduction|conclusion)$", norm)
        or norm in {"references", "reference", "references bibliographiques", "reference bibliographique"}
        or "bibliographie" in norm
        or norm.startswith("annexe")
    )


def _normalize_expose_page_break_title(text):
    """Titre affiché pour les vraies pages finales de l'exposé."""
    clean = _strip_expose_leading_number(text)
    norm = _normalize_match_text(clean)
    if "bibliographie" in norm:
        return "BIBLIOGRAPHIE"
    if norm in {"references", "reference", "references bibliographiques", "reference bibliographique"}:
        return "RÉFÉRENCES BIBLIOGRAPHIQUES"
    if norm.startswith("annexe"):
        return clean.upper()
    if "conclusion" in norm:
        return "CONCLUSION"
    if "introduction" in norm:
        return "INTRODUCTION"
    if "sommaire" in norm:
        return "SOMMAIRE"
    return clean.upper()



def _is_annex_context_key_or_title(key=None, raw_title=None, rendered_title=None):
    """Vrai quand on est dans ANNEXE/ANNEXES/APPENDICE."""
    values = [key, raw_title, rendered_title]
    for value in values:
        raw = str(value or '').replace('_', ' ').strip()
        raw = re.sub(r'^\s*(?:\[SECTION_TITLE\]|\[H[123]\])\s*', '', raw, flags=re.I).strip()
        norm = _normalize_match_text(raw)
        if not norm:
            continue
        if re.match(r'^(annexe|annexes|appendice|appendices)\b', norm):
            return True
    return False

def _is_major_section(doc_type, key, raw_title=None, rendered_title=None):
    """Politique de saut de page par type.

    On partage le moteur académique avec mémoire/projet/stage/exposé, mais on
    ne copie pas la structure rapport_stage dans l'exposé. Pour l'exposé, les
    parties romaines I-, II-, III- sont des titres internes, pas des pages.
    """
    normalized_key = str(key or "").strip().lower().replace(" ", "_")
    title = str(raw_title or rendered_title or key or "").strip()

    if doc_type == "demande":
        return False

    if doc_type == "expose":
        return normalized_key in EXPOSE_PAGE_BREAK_KEYS or _is_expose_page_break_title(title)

    if normalized_key in MAJOR_KEYS:
        return True

    # Rapports/mémoires/projets : chapitres explicites ou clés de chapitre dynamiques.
    if is_chapter_heading(title):
        return True
    if re.match(r"^chapitre_(?:i|ii|iii|iv|v|vi|vii|viii|ix|x|\d+)(?:_|$)", normalized_key, re.I):
        return True

    return False


def _heading_text_is_technical(text):
    """Vrai si un marqueur [H2]/[H3] contient en réalité du code ou des données.

    Correction importante : un vrai titre comme
    ``II- ALGORITHME (PSEUDO-CODE STANDARD)`` ne doit jamais être rejeté comme
    ligne technique uniquement parce qu'il contient des parenthèses ou le mot
    "algorithme". On protège le pseudo-code qui suit, pas le titre lui-même.
    """
    t = str(text or "").strip()
    if not t:
        return False

    clean = _clean_line(t).replace("**", "")

    # Titres réels : ils doivent être rendus comme headings et participer à la
    # numérotation intelligente, même si leur libellé contient "algorithme",
    # "pseudo-code", "formule", etc.
    if re.match(r"^[IVXLCDMivxlcdm]{1,8}(?:\s*[-\.\)]\s*|\s+)[A-Za-zÀ-ÿ]", clean):
        return False
    if _looks_like_simple_numbered_subtitle(clean):
        return False
    if re.match(r"^(?:\d+|[IVXLCDMivxlcdm]+)\.\d+", clean):
        return False

    if is_technical_line(t):
        return True
    if re.match(r"^\[[\d\s,;:.\-+]+\]$", t):
        return True
    if re.match(r"^Étape\s+\d+\b", t, re.I):
        return True
    return False


def _clean_line(text):
    return re.sub(
        r"[\u200b\u200c\u200d\u200e\u200f\u2028\u2029\u00a0\ufeff]",
        "",
        str(text or "").strip(),
    )


def _is_subsection_3(line):
    line = _clean_line(line)
    return bool(re.match(r"^(?:\d+|[IVXLCDMivxlcdm]+)\.\d+\.\d+\b", line))


def _is_subsection_2(line, doc_type="memoire"):
    line = _clean_line(line)
    if doc_type == "demande":
        return False
    # Vrais sous-titres académiques : 1.1 / I.1 / II.2.
    # Pour l'exposé, on accepte seulement les sous-niveaux explicites avec point
    # afin d'éviter que 1. Choix du pivot / 2. Partitionnement deviennent des titres.
    return bool(re.match(r"^(?:\d+|[IVXLCDMivxlcdm]+)\.\d+\b", line))


def _is_section_1(line, doc_type="memoire"):
    line = _clean_line(line)
    if doc_type == "expose":
        return bool(re.match(r"^[IVXLCDMivxlcdm]{1,8}(?:\s*[-\.\)]\s*|\s+)[A-Za-zÀ-ÿ]", line))
    return is_chapter_heading(line)



def _is_memoire_roman_decimal_h3(line):
    """Sous-titre mémoire de niveau 3 : I.1 / II.1 / III.2.

    Limité au type mémoire : ne concerne pas les listes arabes 1- / 2-.
    """
    t = _clean_line(line).replace("**", "")
    t = re.sub(r"^\[H[123]\]", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    if not t or len(t) > 140:
        return False
    # Tester d'abord I.1 / II.1 : is_technical_line(t) rejette parfois les
    # lignes contenant des chiffres, même quand ce sont de vrais sous-titres.
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})\.(\d+(?:\.\d+)*)\.?\s+(.+)$", t)
    if not m:
        return False
    label = m.group(3).strip()
    if not label or len(label) > 110:
        return False
    if label[0].isalpha() and label[0] == label[0].lower():
        return False
    # Ne pas appliquer is_technical_line(label) ici : il rejette à tort
    # des titres académiques courts comme "Définition d’une huile végétale".
    if len(label.split()) > 16 and re.search(r"[.;:!?]\s*$", label):
        return False
    return True


def _normalize_memoire_roman_decimal_h3(line):
    t = _clean_line(line).replace("**", "")
    t = re.sub(r"^\[H[123]\]", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})\.(\d+(?:\.\d+)*)\.?\s*(.*)$", t)
    if not m:
        return t
    base = f"{m.group(1).upper()}.{m.group(2)}"
    title = m.group(3).strip()
    return f"{base}. {title}" if title else base

def _is_memoire_internal_roman_h2(line):
    """Détecte seulement les titres romains internes du mémoire.

    Accepte le cas collé "II.ARBRE Coula edulis" mais refuse :
    - les sous-sections II.1 / III.2 ;
    - les énumérations arabes 1- cause / 2- cause ;
    - les longues phrases narratives.
    """
    t = _clean_line(line).replace("**", "")
    t = re.sub(r"^\[H[123]\]", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    if not t or len(t) > 120:
        return False
    if is_technical_line(t):
        return False
    if re.match(r"^[IVXLCDMivxlcdm]{1,8}\.\d+", t):
        return False
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})\s*[\.\-\)]\s*([A-Za-zÀ-ÿ].*)$", t)
    if not m:
        return False
    label = m.group(2).strip()
    if not label or len(label.split()) > 14:
        return False
    if re.search(r"[;!?]\s*$", label):
        return False
    first = label[0]
    if first.isalpha() and first == first.lower():
        return False
    return True


def _normalize_memoire_internal_roman_h2(line):
    t = _clean_line(line).replace("**", "")
    t = re.sub(r"^\[H[123]\]", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})\s*[\.\-\)]\s*(.+)$", t)
    if not m:
        return t
    return f"{m.group(1).upper()}. {m.group(2).strip()}"


def _strip_heading_marker_and_bold(line):
    t = _clean_line(line).replace("**", "")
    t = re.sub(r"^\[H[123]\]", "", t).strip()
    return re.sub(r"\s+", " ", t).strip()


def _rapport_projet_plain_signature(line):
    """Signature de titre rapport_projet sans numérotation visible.

    Sert à éviter les doublons structurels comme :
    - I. PRESENTATION DU PROJET au début ;
    - II. Présentation du projet vers la fin.

    Le texte source reste conservé, mais le doublon tardif peut être rendu en
    simple sous-titre gras pour ne pas polluer la table des matières.
    """
    t = _strip_heading_marker_and_bold(line)
    t = re.sub(r"^([IVXLCDMivxlcdm]{1,8}|\d{1,2})\s*[\.\-\)]\s*", "", t).strip()
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _is_rapport_projet_presentation_heading(line):
    sig = _rapport_projet_plain_signature(line)
    return sig in {"presentation du projet", "presentation de projet"}


def _is_rapport_projet_letter_subtitle(line):
    """Sous-titre léger a. / b. / a) / b) pour rapport_projet.

    Ce n'est pas un vrai Heading Word : on l'affiche en gras, sans nouvelle
    page et sans l'inclure dans le sommaire principal. Cela évite de toucher aux
    autres types et de polluer la table des matières.
    """
    t = _strip_heading_marker_and_bold(line)
    if not t or len(t) > 120:
        return False
    m = re.match(r"^([a-zA-Z])\s*[\.)]\s+(.+)$", t)
    if not m:
        return False
    letter = m.group(1).lower()
    label = m.group(2).strip()
    # Cas important rapport_projet : "i. PRESENTATION DU PROJET" est un
    # titre romain interne, pas un sous-titre alphabétique. On garde a./b./c.
    # pour les vrais petits sous-titres, mais on évite de déclasser I./V./X.
    if letter in {"i", "v", "x"} and label and (label[0].isupper() or label.isupper()):
        return False
    if not label or len(label.split()) > 14:
        return False
    if re.search(r"[;!?]$", label):
        return False
    return True


def _normalize_rapport_projet_letter_subtitle(line):
    t = _strip_heading_marker_and_bold(line)
    m = re.match(r"^([a-zA-Z])\s*[\.)]\s+(.+)$", t)
    if not m:
        return t
    return f"{m.group(1).lower()}. {m.group(2).strip()}"


def _is_rapport_projet_simple_numeric_heading(line):
    """Vrai sous-titre numérique court : 1. Titre / 4 – titre / 7-Titre.

    Utilisé uniquement dans rapport_projet. Les longues phrases ou énumérations
    restent du contenu normal.
    """
    t = _strip_heading_marker_and_bold(line)
    if not t or len(t) > 130:
        return False
    if re.match(r"^\d+\.\d+", t):
        return False
    m = re.match(r"^\d{1,2}\s*[\.)\-–—]\s*(.+)$", t)
    if not m:
        return False
    label = m.group(1).strip()
    if not label or len(label.split()) > 14:
        return False
    if re.search(r"[;!?]$", label):
        return False
    # Les titres étudiants sont souvent en minuscule, on accepte donc la casse.
    return True


def _normalize_rapport_projet_simple_numeric_heading(line, expected=None):
    t = _strip_heading_marker_and_bold(line)
    m = re.match(r"^(\d{1,2})\s*([\.)\-–—])\s*(.+)$", t)
    if not m:
        return t
    n = int(expected or m.group(1) or 1)
    label = m.group(3).strip()
    return f"{n}. {label}"


def _is_rapport_projet_decimal_heading(line):
    """Sous-titre décimal rapport_projet : 2.1 / 2.1.1."""
    t = _strip_heading_marker_and_bold(line)
    if not t or len(t) > 150:
        return False
    m = re.match(r"^(\d+(?:\.\d+)+)\.?\s+(.+)$", t)
    if not m:
        return False
    label = m.group(2).strip()
    if not label or len(label.split()) > 16:
        return False
    if len(label.split()) > 12 and re.search(r"[.;:!?]$", label):
        return False
    return True


def _normalize_rapport_projet_decimal_heading(line, current_roman=None):
    """Préserve les sous-niveaux décimaux du rapport projet.

    Contrairement au mémoire, un rapport projet peut mélanger CHAPITRE I avec
    des sous-niveaux 2.1 / 3.1 / 4.2. On ne convertit donc pas ces sous-niveaux
    en I.1, car cela casse la continuité visible du document utilisateur.
    """
    t = _strip_heading_marker_and_bold(line)
    m = re.match(r"^(\d+(?:\.\d+)+)\.?\s*(.*)$", t)
    if not m:
        return t
    nums = m.group(1)
    title = m.group(2).strip()
    return f"{nums}. {title}" if title else nums


def _rapport_projet_decimal_heading_level(line, current_roman=None):
    """Niveau des décimaux du rapport projet.

    2.1 dans CHAPITRE II = H2.
    3.1 ou 4.1 dans CHAPITRE I restent H3, car ce sont des sous-niveaux de
    sous-parties internes et non des grandes sous-parties du chapitre.
    """
    t = _strip_heading_marker_and_bold(line)
    m = re.match(r"^(\d+)\.(\d+(?:\.\d+)*)\.?", t)
    if not m:
        return 3
    first = int(m.group(1) or 0)
    rest = m.group(2)
    current = roman_to_int(current_roman) if current_roman else None
    if current and first == current and rest.count('.') == 0:
        return 2
    return 3


def _looks_like_rapport_projet_bare_h2(line):
    """Titre H2 sans préfixe visible, souvent dû à la numérotation Word perdue.

    Version très prudente : seulement les titres nus en MAJUSCULES. Les libellés
    courts en gras ou les puces (« Règne : Plantae », « Question de recherche »)
    restent du contenu normal.
    """
    raw = _clean_line(line).replace("**", "")
    raw = re.sub(r"^\[H[123]\]", "", raw).strip()
    if re.match(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", raw):
        return False
    t = _strip_heading_marker_and_bold(line)
    if not t or len(t) > 95:
        return False
    if is_chapter_heading(t) or _is_subsection_2(t, 'rapport_projet') or _is_subsection_3(t):
        return False
    if _is_rapport_projet_simple_numeric_heading(t) or _is_rapport_projet_letter_subtitle(t):
        return False
    if re.match(r"^[IVXLCDM]+\s*[\.\-\)]\s+", t, re.I):
        return False
    return t.isupper()


def _normalize_rapport_projet_h2(line, expected_seq=None):
    t = _strip_heading_marker_and_bold(line)
    # Titre romain déjà présent : on respecte le numéro source.
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})\s*[\.\-\)]\s*(.+)$", t)
    if m and not re.match(r"^[IVXLCDMivxlcdm]{1,8}\.\d+", t):
        return f"{m.group(1).upper()}. {m.group(2).strip()}"
    prefix = to_roman(expected_seq or 1)
    clean = re.sub(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", t).strip()
    return f"{prefix}. {clean}"


def _marker_plain_line(line):
    """Version lisible d'une ligne pour détecter Source/Tableau/Figure."""
    t = str(line or "").strip().replace("\u00a0", " ")
    t = re.sub(r"^\s*[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", t)
    t = t.replace("**", "").replace("__", "")
    t = re.sub(r"^\s*\*\s*", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _is_table_caption_line(line):
    clean = _marker_plain_line(line)
    # Accepte aussi "Tableau : Titre" avant un vrai tableau.
    return bool(re.match(r"^\s*(Tableau|Table)\s*(?:\d+\s*)?[:\.\-–—]\s*\S", clean, re.I))


def _is_figure_caption_line(line):
    clean = _marker_plain_line(line)
    return bool(re.match(r"^\s*(Figure|Fig\.|Image|Photo|Sch[ée]ma)\s*\d+\s*[:\.\-–—]\s*\S", clean, re.I))

def _title_for_key(key, doc_type, titles, chapter_seq):
    normalized_key = str(key or "").strip().lower().replace(" ", "_")
    title = titles.get(key, str(key).replace("_", " ").upper())

    if doc_type == "expose":
        return title.upper(), None

    if doc_type == "demande" or normalized_key in NON_NUMBERED:
        return title.upper(), None

    roman = to_roman(chapter_seq)
    return f"CHAPITRE {roman} : {title.upper()}", roman


def _prepare_section_title(raw_title, key, doc_type, titles, chapter_seq):
    """Choisit le titre à afficher sans écraser le titre utilisateur."""
    if raw_title:
        if doc_type == "expose":
            if _is_section_1(raw_title, doc_type):
                return normalize_expose_h1(raw_title), None
            return str(raw_title).strip().upper(), None

        if is_chapter_heading(raw_title):
            return normalize_chapter_heading(raw_title, fallback_num=chapter_seq)

        # Si le document donne INTRODUCTION / CONCLUSION sans CHAPITRE, on garde tel quel.
        normalized_key = str(key or "").strip().lower().replace(" ", "_")
        if normalized_key in NON_NUMBERED or doc_type == "demande":
            return str(raw_title).strip().upper(), None

        # Titre majeur non numéroté dans un rapport/mémoire : on l'enveloppe comme chapitre,
        # mais on garde le texte utilisateur en retirant seulement son ancienne numérotation
        # éventuelle (ex. II. MATERIEL ET METHODES).
        roman = to_roman(chapter_seq)
        clean_title = _strip_leading_section_number(raw_title).upper()
        return f"CHAPITRE {roman} : {clean_title}", roman

    return _title_for_key(key, doc_type, titles, chapter_seq)


def _protected_from_heading(text):
    return is_protected_section_title(text)


def _consume_block(lines, i, allowed_prefixes):
    block = lines[i].strip()
    i += 1
    while i < len(lines):
        nxt = lines[i].strip()
        if not nxt:
            i += 1
            continue
        if any(nxt.startswith(prefix) for prefix in allowed_prefixes):
            block += "\n" + nxt
            i += 1
            continue
        break
    return block, i


def _is_source_line(line):
    clean = _marker_plain_line(line)
    return bool(re.match(r"^\s*Source\s*[:：]\s*\S", clean, re.I))


def _source_value(line):
    clean = _marker_plain_line(line)
    value = re.sub(r"^\s*Source\s*[:：]\s*", "", clean, flags=re.I).strip()
    if "|" in value:
        value = next((c.strip() for c in value.split("|") if c.strip()), value).strip()
    return re.sub(r"(?:\s*\|\s*)+$", "", value).strip()

def _is_table_data_continuation(line, block_context=""):
    line = str(line or "").strip()
    if not line:
        return False
    if line.startswith("[") or _is_source_line(line):
        return False
    if re.match(r"^(chapitre|introduction|conclusion|annexe|bibliographie|r[ée]f[ée]rences)\b", line, re.I):
        return False
    if re.match(r"^(tableau|table|figure|fig\.|image|photo|sch[ée]ma)\s*\d+\s*[:.\-–—]", line, re.I):
        return False
    if "|" in line or "\t" in line:
        return True

    # Compatibilité avec les analyses déjà effectuées avant le correctif :
    # les cellules Word multi-paragraphes apparaissaient comme des lignes sans
    # séparateur dans data=. On les garde uniquement pour les matrices/tableaux
    # complexes connus afin de ne pas avaler du texte normal après un tableau.
    ctx = str(block_context or "").lower()
    matrix_markers = (
        "succes", "succès", "echecs", "échecs", "potentialites",
        "potentialités", "obstacles", "forces", "faiblesses",
        "opportunites", "opportunités", "menaces", "sepo", "swot",
        "tache", "tâche", "activites", "activités", "periode", "période",
        "ressources", "objectifs specifiques", "objectifs spécifiques",
    )
    if any(m in ctx for m in matrix_markers) and len(line) <= 260:
        return True
    return False



def _is_simple_enumeration_line(line):
    """1. Texte / 2) Texte : énumération simple, pas titre 1.1."""
    t = _clean_line(line).replace("**", "")
    if not t:
        return False
    if re.match(r"^\d+\.\d+", t):
        return False
    if re.match(r"^\d{1,2}[\.)]\s+\S", t):
        return True
    return False


def _renumber_simple_enumeration_line(line, expected):
    """Normalise les suites 1,2,4 -> 1,2,3 sans toucher au texte."""
    if expected <= 0:
        expected = 1
    def repl(match):
        sep = match.group(2)
        return f"{expected}{sep} "
    return re.sub(r"^(\s*)(\d{1,2})([\.)])\s+", lambda m: f"{m.group(1)}{expected}{m.group(3)} ", str(line), count=1)

def _looks_like_simple_numbered_subtitle(line):
    """1. Avantages / 2. Inconvénients : sous-titre court.

    Une phrase numérotée longue reste une énumération normale.
    """
    t = _clean_line(line).replace("**", "")
    m = re.match(r"^\d{1,2}[\.)]\s+(.+)$", t)
    if not m:
        return False
    label = m.group(1).strip()
    if not label or len(label) > 90 or len(label.split()) > 10:
        return False
    if re.search(r"[.;!?]{1}", label):
        return False
    if is_technical_line(label):
        return False
    first = label[0]
    if first.isalpha() and first == first.lower():
        return False
    return True


def _normalize_expose_part_heading(text, expected_seq=None):
    """Normalise et renumérote les parties internes d'exposé.

    Exemples :
      IV. APPLICATIONS -> V- APPLICATIONS si expected_seq vaut 5
      II) Algorithme   -> II- ALGORITHME
    """
    t = _clean_line(text).replace("**", "")
    t = re.sub(r"^\[(?:H1|H2|H3)\]", "", t).strip()
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})(?:\s*[-\.\)]\s*|\s+)(.+)$", t)
    if not m:
        return str(text or "").strip().upper()
    title = m.group(2).strip(" :-–—\t")
    roman = to_roman(expected_seq) if expected_seq else m.group(1).upper()
    return f"{roman}- {title.upper()}"


def _strip_leading_section_number(text):
    """Retire seulement le préfixe d'un titre devenu chapitre.

    Exemple mémoire : "II. MATERIEL ET METHODES" doit donner
    "CHAPITRE II : MATERIEL ET METHODES", pas
    "CHAPITRE II : II. MATERIEL ET METHODES".
    Le texte utilisateur reste conservé ; on retire uniquement l'ancien numéro.
    """
    value = _clean_line(text).replace("**", "")
    value = re.sub(r"^[IVXLCDMivxlcdm]{1,8}(?:\s*[\.\-\)]\s*|\s+)", "", value).strip()
    value = re.sub(r"^\d+(?:\.\d+)*[\.)\-]?\s+", "", value).strip()
    return value or str(text or "").strip()


def _is_developpement_key(key):
    return str(key or "").strip().lower().replace(" ", "_") in {"developpement", "development", "corps"}


def _consume_table_block(lines, i, doc_type):
    """Consomme uniquement le vrai bloc [TABLE].

    Les lignes Source/Figure/texte normal qui suivent un tableau ne doivent pas
    se retrouver dans le tableau. Les lignes qui ressemblent vraiment à des
    lignes tabulaires restent dans data=, puis ContentManager extrait la Source
    et les lignes aval accidentellement encodées dans le tableau source.
    """
    block = lines[i].strip()
    i += 1
    in_data = False
    while i < len(lines):
        nxt = lines[i].strip()
        if not nxt:
            i += 1
            continue
        low = nxt.lower()
        if _is_source_line(nxt):
            block += "\nsource=" + _source_value(nxt)
            i += 1
            break
        if low.startswith("source="):
            block += "\n" + nxt
            i += 1
            break
        if low.startswith(("caption=", "ref=", "src=", "orientation=", "landscape=")):
            block += "\n" + nxt
            i += 1
            continue
        if low.startswith("data="):
            block += "\n" + nxt
            in_data = True
            i += 1
            continue
        if in_data and _is_table_data_continuation(nxt, block):
            block += "\n" + nxt
            i += 1
            continue
        break
    return block, i


def _normalize_match_text(text):
    import unicodedata
    text = str(text or "").lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _numbering_depth(text):
    t = str(text or "").strip()
    m = re.match(r"^(?:[ivxlcdm]+|\d+)((?:\.\d+)+)\.?\s+", t, re.I)
    if not m:
        return 0
    return m.group(1).count(".")


def _is_final_conclusion_heading(heading_text, lines, index):
    """Détection prudente d'une conclusion finale mal marquée comme sous-titre."""
    norm = _normalize_match_text(heading_text)
    if "conclusion" not in norm:
        return False
    if not ("difficulte" in norm or "difficultes" in norm or "generale" in norm or "general" in norm):
        return False
    if _numbering_depth(heading_text) >= 2:
        return False
    if lines:
        if index < max(0, int(len(lines) * 0.60)):
            return False
        remainder = "\n".join(str(x or "") for x in lines[index + 1:])
        if re.search(r"^\s*CHAPITRE\s+[IVXLCDM\d]+\b", remainder, re.I | re.M):
            return False
    return True


def _peek_table_after_heading(lines, index, doc_type):
    """Repère un tableau qui suit immédiatement un titre.

    Autorise au maximum deux petites lignes d'introduction entre le titre et le
    tableau. Objectif : éviter 'titre en haut de page + grand vide + tableau
    seul sur la page suivante', surtout pour les tableaux paysage.
    """
    intro_lines = []
    j = index + 1
    total_len = 0
    while j < len(lines):
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        if nxt.startswith("[TABLE]") or "[TABLE]" in nxt:
            block, end_idx = _consume_table_block(lines, j, doc_type)
            return intro_lines, block, end_idx
        if nxt.startswith(("[H1]", "[H2]", "[H3]", "[IMAGE]", "[FIGURE]")):
            return None
        if _is_section_1(nxt, doc_type) or _is_subsection_2(nxt, doc_type) or _is_subsection_3(nxt):
            return None
        if _is_source_line(nxt):
            return None
        if len(intro_lines) >= 2:
            return None
        total_len += len(nxt)
        if total_len > 420:
            return None
        intro_lines.append(nxt)
        j += 1
    return None





def _next_significant_is_object(lines, index):
    j = index
    while j < len(lines):
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        return nxt.startswith("[OBJECT]")
    return False

def _next_significant_is_landscape_object(lines, index, cm):
    j = index
    while j < len(lines):
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        media = _consume_media_block_at(lines, j)
        if media and media[0] == "object":
            return cm.needs_landscape(media[1])
        if _is_short_figure_title_line(nxt):
            media = _peek_media_after_caption(lines, j)
            return bool(media and media[0] == "object" and cm.needs_landscape(media[1]))
        if _is_source_line(nxt) or _is_figure_caption_line(nxt):
            j += 1
            continue
        return False
    return False


def _block_has_caption(block):
    return bool(re.search(r"^\s*caption\s*=", str(block or ""), re.I | re.M))


def _append_caption_meta(block, caption):
    if _block_has_caption(block):
        return block
    clean = _marker_plain_line(caption)
    return str(block or "").rstrip() + "\ncaption=" + clean


def _consume_media_block_at(lines, index):
    """Consomme un bloc image/figure/objet en position index."""
    if index >= len(lines):
        return None
    line = str(lines[index] or "").strip()
    if line.startswith("[OBJECT]"):
        block, end_idx = _consume_block(lines, index, ("landscape=", "xml_b64=", "caption="))
        return "object", block, end_idx
    if line.startswith("[IMAGE]"):
        block, end_idx = _consume_block(lines, index, ("src=", "caption=", "orientation=", "landscape=", "original_width_cm=", "original_height_cm=", "width_cm=", "height_cm="))
        return "image", block, end_idx
    if line.startswith("[FIGURE]"):
        block, end_idx = _consume_block(lines, index, ("src=", "caption=", "orientation=", "landscape=", "original_width_cm=", "original_height_cm=", "width_cm=", "height_cm="))
        return "figure", block, end_idx
    return None


def _peek_media_after_caption(lines, index, max_nonempty=3):
    """Cherche un bloc figure/image/objet juste après une légende/titre.

    Recherche locale uniquement : pas de scan complet, donc impact vitesse faible.
    """
    seen = 0
    j = index + 1
    while j < len(lines) and seen < max_nonempty:
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        media = _consume_media_block_at(lines, j)
        if media:
            return media
        if _is_source_line(nxt) or _is_table_caption_line(nxt) or _is_figure_caption_line(nxt):
            return None
        if nxt.startswith(("[TABLE]", "[H1]", "[H2]", "[H3]")):
            return None
        if len(nxt) > 140:
            return None
        seen += 1
        j += 1
    return None


def _peek_table_after_caption(lines, index, doc_type, max_nonempty=3):
    seen = 0
    j = index + 1
    while j < len(lines) and seen < max_nonempty:
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        if nxt.startswith("[TABLE]") or "[TABLE]" in nxt:
            block, end_idx = _consume_table_block(lines, j, doc_type)
            return block, end_idx
        if nxt.startswith(("[IMAGE]", "[FIGURE]", "[OBJECT]", "[H1]", "[H2]", "[H3]")):
            return None
        if _is_source_line(nxt) or _is_figure_caption_line(nxt):
            return None
        if len(nxt) > 140:
            return None
        seen += 1
        j += 1
    return None



def _collect_text_table_after_caption(lines, index, doc_type, max_nonempty=80):
    """Reconstruit prudemment un tableau texte situé après une légende.

    Cas mémoire fréquent : le document source contient des lignes tabulées
    (Rang\tTaxon, Composant\tTeneur\tCommentaires) mais pas de vrai bloc
    [TABLE] dans le modèle extrait. On convertit seulement les lignes qui
    portent un séparateur de cellules explicite (tabulation, |, ou espaces
    multiples), et seulement pour mémoire, afin de ne pas impacter les rapports
    déjà stables.
    """
    if doc_type != "memoire":
        return None

    caption = _marker_plain_line(lines[index])
    rows = []
    source = ""
    seen = 0
    j = index + 1
    started = False

    while j < len(lines) and seen < max_nonempty:
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue

        if not started and re.match(r"^\(?https?://", nxt, re.I):
            source = nxt.strip("() ")
            j += 1
            continue

        if (
            nxt.startswith(("[SECTION_TITLE]", "[H1]", "[H2]", "[H3]", "[IMAGE]", "[FIGURE]", "[OBJECT]"))
            or _is_figure_caption_line(nxt)
            or _is_source_line(nxt)
        ):
            if _is_source_line(nxt):
                source = _source_value(nxt)
                j += 1
            break

        if _is_table_caption_line(nxt):
            break
        if re.match(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", nxt):
            break

        has_separator = ("\t" in nxt) or ("|" in nxt) or bool(re.search(r"\S\s{2,}\S", nxt))
        if not has_separator:
            break

        rows.append(nxt)
        started = True
        j += 1
        seen += 1

    if len(rows) < 2:
        return None

    block = "[TABLE]\ncaption=" + caption + "\ndata=" + "\n".join(rows)
    if source:
        block += "\nsource=" + source
    return block, j


def _has_explicit_figure_caption_near(lines, index, max_nonempty=4):
    seen = 0
    j = index
    while j < len(lines) and seen < max_nonempty:
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        if _is_figure_caption_line(nxt):
            return True
        if nxt.startswith(("[TABLE]", "[H1]", "[H2]", "[H3]")) or _is_table_caption_line(nxt):
            return False
        if len(nxt) > 220:
            return False
        seen += 1
        j += 1
    return False


def _find_explicit_figure_caption_near(lines, index, max_nonempty=4):
    seen = 0
    j = index
    while j < len(lines) and seen < max_nonempty:
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        if _is_figure_caption_line(nxt):
            return _marker_plain_line(nxt), j + 1
        if nxt.startswith(("[TABLE]", "[H1]", "[H2]", "[H3]")) or _is_table_caption_line(nxt):
            return None
        if len(nxt) > 220:
            return None
        seen += 1
        j += 1
    return None


def _is_short_figure_title_line(line):
    t = _marker_plain_line(line)
    if not t or len(t) > 90:
        return False
    if _is_figure_caption_line(t) or _is_table_caption_line(t) or _is_source_line(t):
        return False
    if re.search(r"[.;:!?]\s*$", t):
        return False
    norm = _normalize_match_text(t)
    keywords = ("arbre", "schema", "diagramme", "carte", "photo", "image", "figure", "organigramme")
    return any(k in norm for k in keywords)

def _implicit_object_caption_from_context(last_heading):
    """Caption de secours ultra-ciblée pour objets Word sans légende proche.

    Cas rencontré : section "arbres à problème et arbres à objectifs" avec
    deux objets Word. Le premier objet n'a pas de ligne Figure explicite dans
    les blocs extraits ; la liste source contient pourtant Figure 7. On ajoute
    une légende uniquement lorsque le contexte est très explicite.
    """
    norm = _normalize_match_text(last_heading)
    if "arbre" in norm and "probleme" in norm:
        return "arbre à problème"
    return ""



def _next_significant_is_landscape_table(lines, index, doc_type, cm):
    """Vrai si le prochain bloc utile est encore un groupe tableau paysage.

    Sert à éviter l'enchaînement paysage→portrait→paysage qui crée parfois une
    page blanche entre deux grands tableaux successifs.
    """
    j = index
    while j < len(lines):
        nxt = str(lines[j] or "").strip()
        if not nxt:
            j += 1
            continue
        # Les sources/titres de figures après un tableau ne déclenchent pas un maintien paysage.
        if _is_source_line(nxt):
            j += 1
            continue
        if nxt.startswith("[TABLE]") or "[TABLE]" in nxt:
            block, _ = _consume_table_block(lines, j, doc_type)
            return cm.needs_landscape(block)
        heading_like = (
            nxt.startswith(("[H2]", "[H3]"))
            or _is_subsection_2(nxt, doc_type)
            or _is_subsection_3(nxt)
            or _looks_like_short_pretable_label(nxt)
        )
        if heading_like:
            peek = _peek_table_after_heading(lines, j, doc_type)
            if not peek:
                return False
            _, block, _ = peek
            return cm.needs_landscape(block)
        return False
    return False

def _render_heading_with_landscape_object_if_needed(doc, cm, lines, index, heading_text, level, already_landscape=False):
    """Place un titre directement avec un objet Word paysage.

    Évite le cas visuel : titre seul sur une page portrait, puis grand objet en
    paysage sur la page suivante. Recherche locale uniquement.
    """
    media = _peek_media_after_caption(lines, index, max_nonempty=1)
    if not media:
        return None
    kind, block, end_idx = media
    if kind != "object" or not cm.needs_landscape(block):
        return None
    if not already_landscape:
        cm.get_table_manager().create_landscape_section(doc)
    add_heading(doc, heading_text, level=level, new_page=False)
    cm.set_last_heading(heading_text)
    if _is_annex_context_key_or_title(heading_text):
        cm.set_annex_mode(True)
    cm.add_content(doc, block, preserve=True)
    if not _has_explicit_figure_caption_near(lines, end_idx):
        implicit_caption = _implicit_object_caption_from_context(heading_text)
        if implicit_caption:
            cm.add_figure_caption(doc, implicit_caption)
    if _next_significant_is_landscape_object(lines, end_idx, cm):
        cm._in_landscape_mode = True
    else:
        cm.get_table_manager().create_portrait_section(doc)
        cm._in_landscape_mode = False
    return end_idx


def _render_heading_with_landscape_table_if_needed(doc, cm, lines, index, heading_text, level, doc_type, already_landscape=False):
    """Place titre + petite intro + légende/tableau dans la même section paysage."""
    # Paysage décidé uniquement par TableManager, avec seuils communs et prudents.
    peek = _peek_table_after_heading(lines, index, doc_type)
    if not peek:
        return None
    intro_lines, block, end_idx = peek
    if not cm.needs_landscape(block):
        return None
    if not already_landscape:
        cm.get_table_manager().create_landscape_section(doc)
    add_heading(doc, heading_text, level=level, new_page=False)
    cm.set_last_heading(heading_text)
    if _is_annex_context_key_or_title(heading_text):
        cm.set_annex_mode(True)
    for intro in intro_lines:
        cm.add_content(doc, intro, preserve=False)
    cm.add_content(doc, block, preserve=True)
    if _next_significant_is_landscape_table(lines, end_idx, doc_type, cm):
        cm._in_landscape_mode = True
    else:
        cm.get_table_manager().create_portrait_section(doc)
        cm._in_landscape_mode = False
    return end_idx




def _looks_like_short_pretable_label(line):
    """Titre/étiquette courte juste avant tableau : à garder avec le tableau."""
    t = _marker_plain_line(line)
    if not t or len(t) > 120:
        return False
    if re.match(r"^(tableau|figure|source)\b", t, re.I):
        return False
    return bool(re.match(r"^(?:\d+\s*[-\.)]|[a-zA-Z]\s*[-\)]|[IVXLCDMivxlcdm]+\s*[-\.)])\s*\S", t))

def _render_short_label_with_landscape_table_if_needed(doc, cm, lines, index, line, doc_type, already_landscape=False):
    """Garde petite étiquette + éventuelle phrase courte + tableau paysage ensemble."""
    if not _looks_like_short_pretable_label(line):
        return None
    peek = _peek_table_after_heading(lines, index, doc_type)
    if not peek:
        return None
    intro_lines, block, end_idx = peek
    if not cm.needs_landscape(block):
        return None
    if not already_landscape:
        cm.get_table_manager().create_landscape_section(doc)
    cm.add_content(doc, line, preserve=False)
    for intro in intro_lines:
        cm.add_content(doc, intro, preserve=False)
    cm.add_content(doc, block, preserve=True)
    if _next_significant_is_landscape_table(lines, end_idx, doc_type, cm):
        cm._in_landscape_mode = True
    else:
        cm.get_table_manager().create_portrait_section(doc)
        cm._in_landscape_mode = False
    return end_idx

def _section_starts_with_landscape_table(lines, doc_type, cm):
    """Vrai si la section commence par un sous-titre suivi d'un tableau paysage.

    Permet d'éviter une page contenant seulement le titre de chapitre, puis le
    tableau sur la page suivante. Dans ce cas, le titre de chapitre est placé
    dans la même section paysage que le sous-titre + tableau.
    """
    if not lines:
        return False
    for idx, raw in enumerate(lines):
        line = str(raw or "").strip()
        if not line:
            continue
        is_heading = line.startswith(("[H2]", "[H3]")) or _is_subsection_2(line, doc_type) or _is_subsection_3(line)
        if not is_heading:
            return False
        peek = _peek_table_after_heading(lines, idx, doc_type)
        if not peek:
            return False
        _, block, _ = peek
        return cm.needs_landscape(block)
    return False



# =========================================================
# GRANDES PARTIES ISOLÉES (cas type Donald)
# =========================================================

def _is_part_title_page_candidate(text, doc_type="rapport_stage"):
    """Détecte une page-titre de grande partie, sans l'imposer à l'exposé."""
    if doc_type == "expose":
        return False
    t = _clean_line(text).replace("**", "")
    t = re.sub(r"^\[H[123]\]", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    if not t or len(t) > 180:
        return False
    norm = _normalize_match_text(t)
    part_words = (
        "premiere partie", "première partie", "deuxieme partie", "deuxième partie",
        "troisieme partie", "troisième partie", "quatrieme partie", "quatrième partie",
        "cinquieme partie", "cinquième partie", "sixieme partie", "sixième partie",
    )
    if any(norm.startswith(w) for w in part_words):
        return True
    if re.match(r"^partie\s+(?:[ivxlcdm]+|\d+)\b", norm, re.I):
        return True
    # Pour mémoire/projet, CHAPITRE reste géré par la charte normale ; on ne
    # le force pas en page-titre isolée sauf si le document l'a comme section.
    return False


def _render_part_title_page(doc, title, need_break_before=True):
    """Rend une grande partie seule sur une page, puis démarre le contenu après."""
    clean = _clean_line(title).replace("**", "")
    clean = re.sub(r"^\[H[123]\]", "", clean).strip()
    clean = re.sub(r"\s+", " ", clean).upper()
    if need_break_before:
        doc.add_page_break()
    h = add_heading(doc, clean, level=1, new_page=False)
    try:
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.space_before = Pt(180)
        h.paragraph_format.space_after = Pt(24)
        for r in h.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(16)
            r.font.bold = True
    except Exception:
        pass
    doc.add_page_break()
    return clean


def _drop_initial_expose_manual_outline(lines):
    """Retire le plan manuel en tête d'un exposé, sans supprimer le vrai corps.

    Si plusieurs titres romains se suivent au tout début (I-, II-, III-...),
    c'est presque toujours un plan manuel. On supprime cette navigation et on
    garde le vrai corps qui commence après la ligne CONCLUSION du plan, ou à la
    fin de la séquence initiale si la conclusion n'existe pas.
    """
    if not lines:
        return lines

    def clean_title(line):
        value = str(line or '').strip()
        value = re.sub(r"^\s*\[H[123]\]\s*", "", value).strip()
        return value

    def is_outline_item(line):
        value = clean_title(line)
        return _is_section_1(value, "expose") or _is_expose_page_break_title(value)

    nonempty = [(idx, str(line or '').strip()) for idx, line in enumerate(lines) if str(line or '').strip()]
    if len(nonempty) < 3:
        return lines

    run = []
    for idx, line in nonempty:
        if is_outline_item(line):
            run.append(idx)
            continue
        break

    if len(run) < 3:
        return lines

    # Si la séquence initiale contient CONCLUSION, c'est le signal le plus sûr
    # que tout ce qui précède est le plan. On garde à partir du titre suivant.
    keep_from = None
    for pos, idx in enumerate(run):
        if _normalize_match_text(_strip_expose_leading_number(lines[idx])) == "conclusion":
            if pos + 1 < len(run):
                keep_from = run[pos + 1]
            else:
                keep_from = idx + 1
            break

    # Sans conclusion dans le plan, on supprime toute la suite de titres initiaux.
    if keep_from is None:
        keep_from = run[-1] + 1

    return [line for idx, line in enumerate(lines) if idx >= keep_from]

# =========================================================
# BIBLIOGRAPHIE / RÉFÉRENCES : lignes fusionnées, justifiées
# =========================================================

BIBLIO_KEYS = {"bibliographie", "references_bibliographiques", "references", "reference_bibliographique"}


def _is_bibliography_key(key, raw_title=""):
    norm_key = str(key or "").strip().lower().replace(" ", "_")
    norm_title = _normalize_match_text(raw_title)
    return (
        norm_key in BIBLIO_KEYS
        or "bibliographie" in norm_key
        or "reference" in norm_key
        or "bibliographie" in norm_title
        or "reference" in norm_title
    )


def _clean_bibliography_line(line):
    """Supprime retours artificiels, tabulations et espaces parasites."""
    value = str(line or "").strip()
    value = re.sub(r"^\s*\[H[123]\]\s*", "", value).strip()
    value = value.replace("\t", " ")
    value = re.sub(r"\s+", " ", value).strip()
    return value


def _starts_new_bibliography_entry(line):
    """Détecte prudemment le début d'une nouvelle référence."""
    t = _clean_bibliography_line(line)
    if not t:
        return False
    if re.match(r"^\[\d+\]\s+", t):
        return True
    if re.match(r"^\d{1,3}\s*[\.)\-–—]\s+", t):
        return True
    if re.match(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", t):
        return True
    if re.match(r"^[A-ZÉÈÀÂÊÎÔÛÇ][A-ZÉÈÀÂÊÎÔÛÇ'’\-]{2,}\s*(?:,|\s)\s*[A-Z]\.?", t):
        return True
    if re.match(r"^[A-ZÉÈÀÂÊÎÔÛÇ][A-Za-zÀ-ÿ'’\-]{2,}\s*,\s*[A-Z]", t):
        return True
    return False


def _merge_bibliography_lines(lines):
    """Chaque référence devient un paragraphe justifié, sans tabulation."""
    entries = []
    current = ""
    for raw in lines:
        line = _clean_bibliography_line(raw)
        if not line:
            if current:
                entries.append(current.strip())
                current = ""
            continue
        if _is_bibliography_key("", line):
            continue
        if _starts_new_bibliography_entry(line) and current:
            entries.append(current.strip())
            current = line
        else:
            current = f"{current} {line}".strip() if current else line
    if current:
        entries.append(current.strip())
    return [re.sub(r"\s+", " ", e).strip() for e in entries if e and len(e.strip()) > 1]


def _render_bibliography_content(doc, lines):
    """Rend la bibliographie de tous les types : justifiée, sans tabulations."""
    for entry in _merge_bibliography_lines(lines):
        add_para(doc, entry, preserve=False)

# =========================================================
# BODY BUILDER
# =========================================================

def build_body(doc, content, doc_type="memoire", custom_titles=None, ordered_keys=None, source_file_path=None):
    titles = dict(DEFAULT_TITLES)
    if custom_titles:
        titles.update(custom_titles)

    if not isinstance(content, dict):
        return

    if ordered_keys:
        all_keys = [k for k in ordered_keys if k in content]
        all_keys += [k for k in content.keys() if k not in all_keys]
    else:
        all_keys = list(content.keys())

    cm = ContentManager(source_file_path=source_file_path)
    try:
        cm.analyzer = ContentAnalyzer(ai_service=ask_ai)
    except Exception:
        cm.analyzer = None

    chapter_seq = 1
    current_chapter_roman = None
    rendered_major = 0

    # Compteur global des grandes parties internes de l'exposé.
    # Il doit survivre au passage d'une section à l'autre : si le document donne
    # I puis III, SmartFormat doit rendre I puis II ; si plusieurs blocs de
    # développement sont créés, on ne redémarre pas à I.
    expose_part_seq = 1
    # Rapport_projet : éviter que "Présentation du projet" apparaisse une
    # deuxième fois comme Heading Word loin dans le document quand la source
    # mélange plusieurs logiques. Le contenu reste conservé, seul le doublon
    # est déclassé pour ne pas polluer le sommaire.
    rapport_projet_seen_presentation_global = False

    for key in all_keys:
        raw_value = str(content.get(key, "") or "").strip()
        if not raw_value:
            continue

        raw_title, txt = extract_section_title_marker(raw_value)
        txt = str(txt or "").strip()
        normalized_key = str(key or "").strip().lower().replace(" ", "_")

        # N'afficher aucune section réellement vide.
        if not txt and not raw_title:
            continue

        current_protected_block = _protected_from_heading(raw_title or key)
        lines = txt.split("\n") if txt else []
        if doc_type == "expose":
            lines = _drop_initial_expose_manual_outline(lines)
        section_started_landscape = False

        # Développement d'exposé : section technique sans titre affiché.
        # Elle commence sur une nouvelle page pour isoler l'introduction.
        if doc_type == "expose" and _is_developpement_key(normalized_key):
            if rendered_major > 0:
                doc.add_page_break()
        if not (doc_type == "expose" and _is_developpement_key(normalized_key)):
            raw_section_title_for_part = raw_title or key
            if _is_part_title_page_candidate(raw_section_title_for_part, doc_type):
                section_title = _render_part_title_page(doc, raw_section_title_for_part, need_break_before=(rendered_major > 0))
                cm.set_last_heading(section_title)
                if _is_annex_context_key_or_title(section_title):
                    cm.set_annex_mode(True)
                rendered_major += 1
                current_protected_block = _protected_from_heading(section_title)
                roman = None
                heading_level = 1
                is_major = True
            else:
                section_title, roman = _prepare_section_title(raw_title, key, doc_type, titles, chapter_seq)
                is_major = _is_major_section(doc_type, key, raw_title=raw_title, rendered_title=section_title) or roman is not None
                heading_level = 1
            if doc_type == "expose" and _is_expose_page_break_title(section_title):
                section_title = _normalize_expose_page_break_title(section_title)
                heading_level = 1
                is_major = True
            elif doc_type == "expose" and _is_section_1(section_title, "expose"):
                section_title = _normalize_expose_part_heading(section_title, expose_part_seq)
                expose_part_seq += 1
                # Exposé : les parties I-, II-, III- doivent être de vrais
                # Heading 1 Word pour apparaître au même niveau que les grands
                # titres dans le sommaire et être centrées par le style H1.
                # MAIS elles restent des titres internes : pas de saut de page.
                heading_level = 1
                is_major = False
            cm.set_annex_mode(_is_annex_context_key_or_title(normalized_key, raw_title, section_title))
            if not _is_part_title_page_candidate(raw_section_title_for_part, doc_type):
                section_started_landscape = _section_starts_with_landscape_table(lines, doc_type, cm)
                if section_started_landscape:
                    cm.get_table_manager().create_landscape_section(doc)
                new_page_flag = (rendered_major > 0 and is_major and doc_type != "demande" and not section_started_landscape)
                # Exposé : forcer un vrai saut de page avant les pages finales
                # (CONCLUSION, BIBLIOGRAPHIE, RÉFÉRENCES), même si Word ou le
                # style ignore page_break_before.
                if doc_type == "expose" and new_page_flag and _is_expose_page_break_title(section_title):
                    doc.add_page_break()
                    new_page_flag = False
                add_heading(
                    doc,
                    section_title,
                    level=heading_level,
                    new_page=new_page_flag,
                )
                cm.set_last_heading(section_title)
                if _is_annex_context_key_or_title(section_title):
                    cm.set_annex_mode(True)
                rendered_major += 1
                current_protected_block = current_protected_block or _protected_from_heading(section_title)
                if roman:
                    current_chapter_roman = roman
                    chapter_seq += 1
                elif is_chapter_heading(section_title):
                    section_title2, roman2 = normalize_chapter_heading(section_title, fallback_num=chapter_seq)
                    current_chapter_roman = roman2
                    chapter_seq += 1

        # Bibliographie / références : mise en forme commune à tous les types.
        # Le titre SmartFormat est rendu ci-dessus, puis les lignes sont fusionnées
        # en paragraphes justifiés, sans tabulations ni retours artificiels.
        if _is_bibliography_key(normalized_key, raw_title or key):
            _render_bibliography_content(doc, lines)
            continue

        # IA implicite désactivée : pas de contenu inventé.
        i = 0
        previous_native_object = False

        # Deux compteurs séparés :
        # - subtitle_expected : vrais petits sous-titres détectés en H3
        #   (1. Choix du pivot, 2. Partitionnement, 3. Récursion) ;
        # - enum_expected : simples énumérations de contenu.
        # Avant, le même compteur était remis à 1 après chaque H3, ce qui donnait
        # 1., 1., 1. partout.
        subtitle_expected = 1
        enum_expected = 1

        # Rapport projet : compteurs internes par chapitre.
        # H2 : I., II., III. ; H3 : 1., 2., 3. ; lettres : a., b.
        rapport_projet_h2_seq = 1
        rapport_projet_h3_seq = 1

        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue

            # -------------------------
            # PAGE-TITRE DE GRANDE PARTIE
            # -------------------------
            if _is_part_title_page_candidate(line, doc_type):
                rendered = _render_part_title_page(doc, line, need_break_before=True)
                cm.set_last_heading(rendered)
                current_protected_block = _protected_from_heading(rendered)
                rendered_major += 1
                subtitle_expected = 1
                enum_expected = 1
                i += 1
                previous_native_object = False
                continue

            # -------------------------
            # TABLE
            # -------------------------
            if line.startswith("[TABLE]") or "[TABLE]" in line:
                block, i = _consume_table_block(lines, i, doc_type)
                if cm.needs_landscape(block):
                    cm.get_table_manager().create_landscape_section(doc)
                    cm.add_content(doc, block, preserve=True)
                    cm.get_table_manager().create_portrait_section(doc)
                else:
                    cm.add_content(doc, block, preserve=True)
                previous_native_object = False
                continue

            # -------------------------
            # OBJET WORD NATIF (formes, organigrammes, arbres)
            # -------------------------
            if line.startswith("[OBJECT]"):
                block, i = _consume_block(lines, i, ("landscape=", "xml_b64="))
                if cm.needs_landscape(block):
                    already_landscape = getattr(cm, "_in_landscape_mode", False)
                    if not already_landscape:
                        cm.get_table_manager().create_landscape_section(doc)
                    cm.add_content(doc, block, preserve=True)
                    if not _has_explicit_figure_caption_near(lines, i):
                        implicit_caption = _implicit_object_caption_from_context(cm.last_heading)
                        if implicit_caption:
                            cm.add_figure_caption(doc, implicit_caption)
                    if _next_significant_is_object(lines, i):
                        cm._in_landscape_mode = True
                    else:
                        cm.get_table_manager().create_portrait_section(doc)
                        cm._in_landscape_mode = False
                else:
                    cm.add_content(doc, block, preserve=True)
                    if not _has_explicit_figure_caption_near(lines, i):
                        implicit_caption = _implicit_object_caption_from_context(cm.last_heading)
                        if implicit_caption:
                            cm.add_figure_caption(doc, implicit_caption)
                previous_native_object = True
                continue

            # -------------------------
            # FIGURE / IMAGE
            # -------------------------
            if line.startswith("[FIGURE]"):
                block, i = _consume_block(lines, i, ("caption=", "src=", "orientation=", "landscape=", "original_width_cm=", "original_height_cm=", "width_cm=", "height_cm="))
                cm.add_content(doc, block, preserve=True)
                previous_native_object = False
                continue

            if line.startswith("[IMAGE]"):
                images_block = []
                while i < len(lines) and lines[i].strip().startswith("[IMAGE]"):
                    block, i = _consume_block(lines, i, ("src=", "caption=", "orientation=", "landscape=", "original_width_cm=", "original_height_cm=", "width_cm=", "height_cm="))
                    images_block.append(block)
                if cm.is_annex_mode():
                    # ANNEXES = zone protégée : pas de galerie, pas de redimensionnement,
                    # pas de légende globale générée.
                    for img_block in images_block:
                        cm.add_content(doc, img_block, preserve=True)
                elif len(images_block) > 1:
                    cm.add_image_gallery(doc, images_block, annex_title=cm.last_heading)
                else:
                    cm.add_content(doc, images_block[0], preserve=True)
                previous_native_object = False
                continue

            # -------------------------
            # TITRE DE SECTION INLINE
            # -------------------------
            if line.startswith("[SECTION_TITLE]"):
                heading_text = line.split("]", 1)[1].strip()
                if _is_annex_context_key_or_title(heading_text):
                    heading_text = heading_text.upper()
                    add_heading(doc, heading_text, level=1, new_page=(rendered_major > 0 and doc_type != "demande"))
                    cm.set_last_heading(heading_text)
                    cm.set_annex_mode(True)
                    rendered_major += 1
                    current_protected_block = _protected_from_heading(heading_text)
                    subtitle_expected = 1
                    enum_expected = 1
                    i += 1
                    continue

            # -------------------------
            # TITRES EXPLICITES
            # -------------------------
            if line.startswith("[H1]"):
                heading_text = line[4:].strip()
                if _heading_text_is_technical(heading_text):
                    cm.add_content(doc, heading_text, preserve=True)
                    i += 1
                    previous_native_object = False
                    continue
                if doc_type == "expose":
                    # Dans l'exposé, les titres romains I-, II-, III- sont des
                    # sous-parties visibles, sauf les vraies pages finales
                    # (CONCLUSION, BIBLIOGRAPHIE, RÉFÉRENCES, ANNEXES).
                    if _is_expose_page_break_title(heading_text):
                        heading_text = _normalize_expose_page_break_title(heading_text)
                        add_heading(doc, heading_text, level=1, new_page=True)
                        cm.set_last_heading(heading_text)
                        if _is_annex_context_key_or_title(heading_text):
                            cm.set_annex_mode(True)
                        current_protected_block = _protected_from_heading(heading_text)
                        subtitle_expected = 1
                        enum_expected = 1
                        i += 1
                        continue
                    if _is_section_1(heading_text, "expose"):
                        heading_text = _normalize_expose_part_heading(heading_text, expose_part_seq)
                        expose_part_seq += 1
                        add_heading(doc, heading_text, level=1, new_page=False)
                        cm.set_last_heading(heading_text)
                        if _is_annex_context_key_or_title(heading_text):
                            cm.set_annex_mode(True)
                        current_protected_block = _protected_from_heading(heading_text)
                        subtitle_expected = 1
                        enum_expected = 1
                        i += 1
                        continue
                    heading_text = heading_text.upper()
                elif is_chapter_heading(heading_text):
                    heading_text, current_chapter_roman = normalize_chapter_heading(heading_text, fallback_num=chapter_seq)
                    chapter_seq += 1
                else:
                    heading_text = heading_text.upper()
                is_major_h1 = _is_major_section(doc_type, heading_text, raw_title=heading_text, rendered_title=heading_text)
                add_heading(doc, heading_text, level=1, new_page=(rendered_major > 0 and doc_type != "demande" and is_major_h1))
                cm.set_last_heading(heading_text)
                if _is_annex_context_key_or_title(heading_text):
                    cm.set_annex_mode(True)
                if is_major_h1:
                    rendered_major += 1
                current_protected_block = _protected_from_heading(heading_text)
                subtitle_expected = 1
                enum_expected = 1
                i += 1
                continue

            if line.startswith("[H2]"):
                heading_text = line[4:].strip()
                if _heading_text_is_technical(heading_text):
                    cm.add_content(doc, heading_text, preserve=True)
                    i += 1
                    previous_native_object = False
                    continue
                new_page_for_final = _is_final_conclusion_heading(heading_text, lines, i)
                heading_level = 2
                if doc_type == "expose" and _is_expose_page_break_title(heading_text):
                    heading_text = _normalize_expose_page_break_title(heading_text)
                    heading_level = 1
                    new_page_for_final = True
                elif doc_type == "expose" and _is_section_1(heading_text, "expose"):
                    heading_text = _normalize_expose_part_heading(heading_text, expose_part_seq)
                    expose_part_seq += 1
                    # Même règle que ci-dessus : vrai Heading 1 Word, mais
                    # sans logique de nouvelle page pour les parties romaines.
                    heading_level = 1
                    new_page_for_final = False
                elif doc_type == "expose" and _is_subsection_2(heading_text, "expose"):
                    heading_text = normalize_subheading(heading_text, current_chapter_roman, doc_type)
                    heading_level = 2
                    new_page_for_final = False
                elif doc_type == "memoire" and _is_memoire_roman_decimal_h3(heading_text):
                    heading_text = _normalize_memoire_roman_decimal_h3(heading_text)
                    heading_level = 3
                    new_page_for_final = False
                elif doc_type == "memoire" and _is_memoire_internal_roman_h2(heading_text):
                    heading_text = _normalize_memoire_internal_roman_h2(heading_text)
                    heading_level = 2
                    new_page_for_final = False
                elif doc_type == "rapport_projet":
                    if _is_rapport_projet_presentation_heading(heading_text):
                        if rapport_projet_seen_presentation_global:
                            # Doublon tardif du titre "Présentation du projet" :
                            # on le conserve dans le corps, mais pas comme Heading Word.
                            add_para(doc, _strip_heading_marker_and_bold(heading_text), preserve=True, bold=True)
                            i += 1
                            previous_native_object = False
                            continue
                        rapport_projet_seen_presentation_global = True
                    if _is_rapport_projet_letter_subtitle(heading_text):
                        # a. / b. / A. / B. : sous-titre léger, pas dans le sommaire.
                        add_para(doc, _normalize_rapport_projet_letter_subtitle(heading_text), preserve=True, bold=True)
                        i += 1
                        previous_native_object = False
                        continue
                    if _is_rapport_projet_decimal_heading(heading_text):
                        heading_text = _normalize_rapport_projet_decimal_heading(heading_text, current_chapter_roman)
                        heading_level = _rapport_projet_decimal_heading_level(heading_text, current_chapter_roman)
                    elif _is_rapport_projet_simple_numeric_heading(heading_text):
                        heading_text = _normalize_rapport_projet_simple_numeric_heading(heading_text, rapport_projet_h3_seq)
                        rapport_projet_h3_seq += 1
                        heading_level = 3
                    elif _looks_like_rapport_projet_bare_h2(heading_text) or _is_memoire_internal_roman_h2(heading_text):
                        heading_text = _normalize_rapport_projet_h2(heading_text, rapport_projet_h2_seq)
                        rapport_projet_h2_seq += 1
                        rapport_projet_h3_seq = 1
                        heading_level = 2
                    else:
                        heading_text = normalize_subheading(heading_text, current_chapter_roman, doc_type)
                else:
                    heading_text = normalize_subheading(heading_text, current_chapter_roman, doc_type)
                if not new_page_for_final:
                    grouped_i = _render_heading_with_landscape_table_if_needed(doc, cm, lines, i, heading_text, heading_level, doc_type, already_landscape=(section_started_landscape or getattr(cm, "_in_landscape_mode", False)))
                    if grouped_i is not None:
                        current_protected_block = _protected_from_heading(heading_text)
                        section_started_landscape = getattr(cm, "_in_landscape_mode", False)
                        i = grouped_i
                        continue
                add_heading(doc, heading_text, level=heading_level, new_page=new_page_for_final)
                cm.set_last_heading(heading_text)
                if _is_annex_context_key_or_title(heading_text):
                    cm.set_annex_mode(True)
                current_protected_block = _protected_from_heading(heading_text)
                subtitle_expected = 1
                enum_expected = 1
                i += 1
                continue

            if line.startswith("[H3]"):
                heading_text = line[4:].strip()
                if _heading_text_is_technical(heading_text):
                    cm.add_content(doc, heading_text, preserve=True)
                    i += 1
                    previous_native_object = False
                    continue
                new_page_for_final = _is_final_conclusion_heading(heading_text, lines, i)
                if doc_type == "rapport_projet":
                    if _is_rapport_projet_presentation_heading(heading_text):
                        if rapport_projet_seen_presentation_global:
                            add_para(doc, _strip_heading_marker_and_bold(heading_text), preserve=True, bold=True)
                            i += 1
                            previous_native_object = False
                            continue
                        rapport_projet_seen_presentation_global = True
                    if _is_rapport_projet_letter_subtitle(heading_text):
                        add_para(doc, _normalize_rapport_projet_letter_subtitle(heading_text), preserve=True, bold=True)
                        i += 1
                        previous_native_object = False
                        continue
                    if _is_rapport_projet_decimal_heading(heading_text):
                        heading_text = _normalize_rapport_projet_decimal_heading(heading_text, current_chapter_roman)
                        heading_level = _rapport_projet_decimal_heading_level(heading_text, current_chapter_roman)
                        add_heading(doc, heading_text, level=heading_level, new_page=False)
                        cm.set_last_heading(heading_text)
                        if _is_annex_context_key_or_title(heading_text):
                            cm.set_annex_mode(True)
                        current_protected_block = _protected_from_heading(heading_text)
                        if heading_level == 2:
                            rapport_projet_h3_seq = 1
                        i += 1
                        continue
                    if _is_rapport_projet_simple_numeric_heading(heading_text):
                        heading_text = _normalize_rapport_projet_simple_numeric_heading(heading_text, rapport_projet_h3_seq)
                        rapport_projet_h3_seq += 1
                        add_heading(doc, heading_text, level=3, new_page=False)
                        cm.set_last_heading(heading_text)
                        if _is_annex_context_key_or_title(heading_text):
                            cm.set_annex_mode(True)
                        current_protected_block = _protected_from_heading(heading_text)
                        i += 1
                        continue
                    heading_text = normalize_subheading(heading_text, current_chapter_roman, doc_type)
                    new_page_for_final = False
                elif doc_type == "expose" and _is_subsection_2(heading_text, "expose"):
                    heading_text = normalize_subheading(heading_text, current_chapter_roman, doc_type)
                    new_page_for_final = False
                elif doc_type == "expose" and _is_simple_enumeration_line(heading_text):
                    heading_text = _renumber_simple_enumeration_line(heading_text, subtitle_expected)
                    subtitle_expected += 1
                    enum_expected = 1
                    new_page_for_final = False
                else:
                    heading_text = normalize_subheading(heading_text, current_chapter_roman, doc_type)
                if not new_page_for_final:
                    grouped_i = _render_heading_with_landscape_object_if_needed(doc, cm, lines, i, heading_text, 3, already_landscape=(section_started_landscape or getattr(cm, "_in_landscape_mode", False)))
                    if grouped_i is not None:
                        current_protected_block = _protected_from_heading(heading_text)
                        section_started_landscape = getattr(cm, "_in_landscape_mode", False)
                        i = grouped_i
                        continue
                    grouped_i = _render_heading_with_landscape_table_if_needed(doc, cm, lines, i, heading_text, 3, doc_type, already_landscape=(section_started_landscape or getattr(cm, "_in_landscape_mode", False)))
                    if grouped_i is not None:
                        current_protected_block = _protected_from_heading(heading_text)
                        section_started_landscape = getattr(cm, "_in_landscape_mode", False)
                        i = grouped_i
                        continue
                add_heading(doc, heading_text, level=3, new_page=new_page_for_final)
                cm.set_last_heading(heading_text)
                if _is_annex_context_key_or_title(heading_text):
                    cm.set_annex_mode(True)
                current_protected_block = _protected_from_heading(heading_text)
                # Ne pas remettre subtitle_expected à 1 ici : sinon tous les H3
                # deviennent 1., 1., 1.
                i += 1
                continue

            # -------------------------
            # TITRES DÉTECTÉS
            # -------------------------
            if doc_type == "rapport_projet" and _is_rapport_projet_presentation_heading(line):
                if rapport_projet_seen_presentation_global:
                    add_para(doc, _strip_heading_marker_and_bold(line), preserve=True, bold=True)
                    current_protected_block = False
                    previous_native_object = False
                    i += 1
                    continue
                rapport_projet_seen_presentation_global = True

            if doc_type == "rapport_projet" and _is_rapport_projet_letter_subtitle(line):
                line = _normalize_rapport_projet_letter_subtitle(line)
                add_para(doc, line, preserve=True, bold=True)
                current_protected_block = False
                previous_native_object = False
                i += 1
                continue

            if doc_type == "rapport_projet" and _is_rapport_projet_decimal_heading(line):
                line = _normalize_rapport_projet_decimal_heading(line, current_chapter_roman)
                level = _rapport_projet_decimal_heading_level(line, current_chapter_roman)
                add_heading(doc, line, level=level, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                if level == 2:
                    rapport_projet_h3_seq = 1
                i += 1
                continue

            if doc_type == "rapport_projet" and _is_rapport_projet_simple_numeric_heading(line):
                line = _normalize_rapport_projet_simple_numeric_heading(line, rapport_projet_h3_seq)
                rapport_projet_h3_seq += 1
                add_heading(doc, line, level=3, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                i += 1
                continue

            if doc_type == "rapport_projet" and (_looks_like_rapport_projet_bare_h2(line) or _is_memoire_internal_roman_h2(line)):
                line = _normalize_rapport_projet_h2(line, rapport_projet_h2_seq)
                rapport_projet_h2_seq += 1
                rapport_projet_h3_seq = 1
                add_heading(doc, line, level=2, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                i += 1
                continue

            if doc_type == "memoire" and _is_memoire_roman_decimal_h3(line):
                line = _normalize_memoire_roman_decimal_h3(line)
                add_heading(doc, line, level=3, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                i += 1
                continue

            if doc_type == "memoire" and _is_memoire_internal_roman_h2(line):
                line = _normalize_memoire_internal_roman_h2(line)
                add_heading(doc, line, level=2, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                subtitle_expected = 1
                enum_expected = 1
                i += 1
                continue

            if _is_section_1(line, doc_type):
                if doc_type == "expose":
                    if _is_expose_page_break_title(line):
                        line = _normalize_expose_page_break_title(line)
                        add_heading(doc, line, level=1, new_page=True)
                    else:
                        # I-, II-, III- restent des titres internes de l'exposé.
                        line = _normalize_expose_part_heading(line, expose_part_seq)
                        expose_part_seq += 1
                        add_heading(doc, line, level=1, new_page=False)
                    current_chapter_roman = None
                else:
                    line, current_chapter_roman = normalize_chapter_heading(line, fallback_num=chapter_seq)
                    add_heading(doc, line, level=1, new_page=(rendered_major > 0))
                    chapter_seq += 1
                    rendered_major += 1
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                subtitle_expected = 1
                enum_expected = 1
                if doc_type == "rapport_projet":
                    rapport_projet_h2_seq = 1
                    rapport_projet_h3_seq = 1
                i += 1
                continue

            # Captions présentes dans le document source : on les transforme en
            # vraies légendes Word, sans inventer de numérotation supplémentaire
            # si elles ont déjà été associées au tableau/image précédent.
            if _is_figure_caption_line(line):
                # Légende/titre placé au-dessus d'une image/objet : on remet
                # l'objet d'abord puis la vraie légende Word dessous.
                media = _peek_media_after_caption(lines, i)
                if media:
                    kind, block, end_idx = media
                    if kind in {"image", "figure"}:
                        cm.add_content(doc, _append_caption_meta(block, line), preserve=True)
                    else:
                        if cm.needs_landscape(block):
                            cm.get_table_manager().create_landscape_section(doc)
                            cm.add_content(doc, block, preserve=True)
                            cm.add_figure_caption(doc, _marker_plain_line(line))
                            cm.get_table_manager().create_portrait_section(doc)
                        else:
                            cm.add_content(doc, block, preserve=True)
                            cm.add_figure_caption(doc, _marker_plain_line(line))
                    i = end_idx
                    previous_native_object = False
                    continue
                # Légende placée sous un objet/image déjà inséré : on crée la
                # vraie Caption Word au lieu de l'ignorer.
                cm.add_figure_caption(doc, _marker_plain_line(line))
                i += 1
                previous_native_object = False
                continue

            if _is_table_caption_line(line):
                # Titre de tableau placé avant le tableau : la légende Word doit
                # rester au-dessus et être liée à la table des tableaux.
                peek_table = _peek_table_after_caption(lines, i, doc_type)
                if peek_table:
                    block, end_idx = peek_table
                    cm.add_content(doc, _append_caption_meta(block, line), preserve=True)
                    i = end_idx
                    previous_native_object = False
                    continue
                text_table = _collect_text_table_after_caption(lines, i, doc_type)
                if text_table:
                    block, end_idx = text_table
                    cm.add_content(doc, block, preserve=True)
                    i = end_idx
                    previous_native_object = False
                    continue
                cm.add_table_caption(doc, _marker_plain_line(line))
                i += 1
                previous_native_object = False
                continue

            if _is_short_figure_title_line(line):
                # Cas arbres/diagrammes : titre court au-dessus d'un objet.
                # On évite le rendu "titre seul sur une page" en groupant
                # titre+objet+légende. Si une légende Figure explicite existe
                # juste après l'objet, elle est utilisée et consommée.
                media = _peek_media_after_caption(lines, i)
                if media:
                    kind, block, end_idx = media
                    found_caption = _find_explicit_figure_caption_near(lines, end_idx)
                    caption_text = found_caption[0] if found_caption else _marker_plain_line(line)
                    final_idx = found_caption[1] if found_caption else end_idx
                    if kind in {"image", "figure"}:
                        cm.add_content(doc, _append_caption_meta(block, caption_text), preserve=True)
                    else:
                        if cm.needs_landscape(block):
                            already_landscape = getattr(cm, "_in_landscape_mode", False)
                            if not already_landscape:
                                cm.get_table_manager().create_landscape_section(doc)
                            else:
                                doc.add_page_break()
                            # Pour les objets Word flottants très grands, une
                            # caption placée après peut être recouverte. On la
                            # place donc avant l'objet uniquement dans ce cas
                            # de secours, afin qu'elle soit visible et alimente
                            # la table d'illustrations.
                            cm.add_figure_caption(doc, caption_text)
                            cm.add_content(doc, block, preserve=True)
                            cm.get_table_manager().create_portrait_section(doc)
                            cm._in_landscape_mode = False
                        else:
                            cm.add_content(doc, block, preserve=True)
                            cm.add_figure_caption(doc, caption_text)
                    i = final_idx
                    previous_native_object = False
                    continue

            if _is_source_line(line):
                cm.add_content(doc, "[SOURCE]\nsource=" + _source_value(line), preserve=True)
                i += 1
                continue

            # Exposé : les sous-titres I.1, I.1.1, III.2 doivent être détectés
            # avant is_technical_line(), qui les confond parfois avec des données.
            if doc_type == "expose" and _is_subsection_3(line):
                line = normalize_subheading(line, current_chapter_roman, doc_type)
                add_heading(doc, line, level=3, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                i += 1
                continue

            if doc_type == "expose" and _is_subsection_2(line, "expose"):
                line = normalize_subheading(line, current_chapter_roman, doc_type)
                add_heading(doc, line, level=2, new_page=False)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)
                i += 1
                continue

            if current_protected_block or is_technical_line(line):
                cm.add_content(doc, line, preserve=True)
                i += 1
                continue

            if _is_subsection_3(line):
                new_page_for_final = _is_final_conclusion_heading(line, lines, i)
                line = normalize_subheading(line, current_chapter_roman, doc_type)
                if not new_page_for_final:
                    grouped_i = _render_heading_with_landscape_table_if_needed(doc, cm, lines, i, line, 3, doc_type, already_landscape=(section_started_landscape or getattr(cm, "_in_landscape_mode", False)))
                    if grouped_i is not None:
                        current_protected_block = _protected_from_heading(line)
                        section_started_landscape = getattr(cm, "_in_landscape_mode", False)
                        i = grouped_i
                        continue
                add_heading(doc, line, level=3, new_page=new_page_for_final)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)

            elif _is_subsection_2(line, doc_type):
                new_page_for_final = _is_final_conclusion_heading(line, lines, i)
                line = normalize_subheading(line, current_chapter_roman, doc_type)
                # En mémoire, I.1 / II.1 / III.2 sont des sous-titres H3.
                # En rapport_projet, II.1 est H2, II.1.1 est H3.
                if doc_type == "memoire" and re.match(r"^[IVXLCDM]+\.\d+", line, re.I):
                    heading_level = 3
                elif doc_type == "rapport_projet" and re.match(r"^[IVXLCDM]+\.\d+\.\d+", line, re.I):
                    heading_level = 3
                else:
                    heading_level = 2
                if not new_page_for_final:
                    grouped_i = _render_heading_with_landscape_table_if_needed(doc, cm, lines, i, line, heading_level, doc_type, already_landscape=(section_started_landscape or getattr(cm, "_in_landscape_mode", False)))
                    if grouped_i is not None:
                        current_protected_block = _protected_from_heading(line)
                        section_started_landscape = getattr(cm, "_in_landscape_mode", False)
                        i = grouped_i
                        continue
                add_heading(doc, line, level=heading_level, new_page=new_page_for_final)
                cm.set_last_heading(line)
                current_protected_block = _protected_from_heading(line)

            else:
                grouped_i = _render_short_label_with_landscape_table_if_needed(doc, cm, lines, i, line, doc_type, already_landscape=(section_started_landscape or getattr(cm, "_in_landscape_mode", False)))
                if grouped_i is not None:
                    section_started_landscape = getattr(cm, "_in_landscape_mode", False)
                    subtitle_expected = 1
                    enum_expected = 1
                    i = grouped_i
                    continue
                if doc_type == "expose" and _looks_like_simple_numbered_subtitle(line) and not current_protected_block:
                    line = _renumber_simple_enumeration_line(line, subtitle_expected)
                    subtitle_expected += 1
                    enum_expected = 1
                    add_heading(doc, line, level=3, new_page=False)
                    cm.set_last_heading(line)
                    previous_native_object = False
                else:
                    if doc_type in ACADEMIC_TYPES and _is_simple_enumeration_line(line) and not current_protected_block:
                        line = _renumber_simple_enumeration_line(line, enum_expected)
                        enum_expected += 1
                    cm.add_content(doc, line, preserve=False)
                    previous_native_object = False

            i += 1
