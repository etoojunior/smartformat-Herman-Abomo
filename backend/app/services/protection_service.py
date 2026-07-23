"""
Protection non destructive des contenus sensibles SmartFormat.

Objectif : empêcher la réécriture ou la transformation des blocs qui ne
sont pas du texte rédactionnel classique : algorithmes, code, formules,
tableaux, figures, images, schémas, références, liens, données chiffrées.
"""

from __future__ import annotations

import re
import unicodedata


PROTECTED_TITLE_KEYWORDS = {
    "algorithme",
    "algorithm",
    "pseudo code",
    "pseudo-code",
    "pseudocode",
    "programme",
    "program",
    "code",
    "formule",
    "formula",
    "equation",
    "équation",
    "tableau",
    "table",
    "figure",
    "image",
    "schema",
    "schéma",
    "bibliographie",
    "references",
    "références",
    "references bibliographiques",
    "références bibliographiques",
    "annexe",
    "annexes",
}

TECHNICAL_KEYWORDS = {
    "quicksort",
    "partition",
    "pivot",
    "pivotindex",
    "retourner",
    "return",
    "début",
    "debut",
    "fin",
    "si",
    "alors",
    "pour",
    "faire",
    "fin si",
    "fin pour",
    "tant que",
    "while",
    "for",
    "if",
    "else",
    "endif",
    "endfor",
    "fonction",
    "function",
    "class",
    "def",
    "print",
    "input",
}

TECHNICAL_SYMBOLS = (
    "←", "→", "=>", "<=", ">=", "==", "!=", ":=", "++", "--",
    "{", "}", "[", "]", "&&", "||",
)

URL_RE = re.compile(r"(?:https?://|www\.|doi\b|url\b|lien\s*:)", re.IGNORECASE)
FUNCTION_CALL_RE = re.compile(r"\b[A-Za-z_À-ÿ][A-Za-z0-9_À-ÿ]*\s*\([^)]*\)")
CODE_ASSIGN_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\s*(?:=|←|:=)\s*.+")
ROMAN_H1_RE = re.compile(
    r"^\s*([IVXLCDMivxlcdm]{1,8})(?:\s*[-\.\)]\s*|\s+)(.+?)\s*$"
)

BULLET_PREFIX_RE = re.compile(r"^\s*[-*•▪▸◆→✓✔⚫⬛▣○‣⁃◦\uf0b7\u2022]\s+")
ENUMERATION_RE = re.compile(
    r"^\s*(?:\d+|[a-zA-Z]|[ivxlcdmIVXLCDM]+)[\.\)]\s+\S"
)


def normalize_for_match(text: str) -> str:
    """Minuscules, sans accents, espaces normalisés."""
    value = unicodedata.normalize("NFKD", str(text or "").lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"[\-_–—:/()]+", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def strip_heading_number(text: str) -> str:
    """Retire un préfixe de titre : II-, II., CHAPITRE I, etc."""
    value = str(text or "").strip()
    value = re.sub(r"^\s*CHAPITRE\s+[IVXLCDMivxlcdm\d]+\s*[:\-–—.]?\s*", "", value, flags=re.I)
    value = re.sub(r"^\s*[IVXLCDMivxlcdm]{1,8}\s*[-\.\)]\s*", "", value)
    value = re.sub(r"^\s*\d+(?:\.\d+)*\s*[-\.\)]\s*", "", value)
    return value.strip()


def is_protected_section_title(title: str) -> bool:
    """Vrai si le titre désigne un bloc qu'on ne doit pas reformuler."""
    if not title:
        return False

    clean = normalize_for_match(strip_heading_number(title))
    if not clean:
        return False

    for keyword in PROTECTED_TITLE_KEYWORDS:
        if normalize_for_match(keyword) in clean:
            return True

    return False


def is_url_or_reference_line(line: str) -> bool:
    value = str(line or "").strip()
    if not value:
        return False

    if URL_RE.search(value):
        return True

    # Les références bibliographiques [1] ... restent protégées.
    if re.match(r"^\s*\[\d+\]\s+", value):
        return True

    # Une ligne "1. Choix du pivot" est une énumération, pas une référence.
    # On ne protège les références numérotées simples que si elles contiennent
    # des indices bibliographiques forts.
    if re.match(r"^\s*\(?\d+\)?[\.)]\s+", value):
        return bool(re.search(r"\(\d{4}\)|\b(journal|press|edition|vol\.|doi|http|lien\s*:)", value, re.I))

    return False


def is_technical_line(line: str) -> bool:
    """
    Détecte une ligne de code/pseudo-code/formule/donnée technique.
    Cette fonction ne doit pas être trop agressive sur les simples phrases.
    """
    value = str(line or "").strip()
    if not value:
        return False

    if is_url_or_reference_line(value):
        return True

    # Une ligne à puce reste une puce, même si elle contient des mots techniques
    # ou une notation comme O(n²). Sinon elle est rendue en paragraphe brut.
    if BULLET_PREFIX_RE.match(value):
        return False

    # Les énumérations rédactionnelles restent des énumérations, pas du code.
    # Exemple : "1. Choix du pivot" n'est pas automatiquement protégé.
    if ENUMERATION_RE.match(value) and not any(sym in value for sym in TECHNICAL_SYMBOLS):
        # Une énumération rédigée comme "1. Choix du pivot" ou
        # "2. Partitionnement" n'est pas du pseudo-code. Les mots techniques
        # seuls ne suffisent pas à protéger la ligne : elle doit rester une
        # liste/énumération formatable.
        if not FUNCTION_CALL_RE.search(value) and not CODE_ASSIGN_RE.search(value):
            return False

    if any(symbol in value for symbol in TECHNICAL_SYMBOLS):
        return True

    if FUNCTION_CALL_RE.search(value):
        return True

    if CODE_ASSIGN_RE.search(value):
        return True

    low = normalize_for_match(value)

    # Mots-clés de pseudo-code avec contexte minimal.
    if re.match(r"^(si|if)\b.+\b(alors|then)\b", low):
        return True
    if re.match(r"^(pour|for)\b.+\b(faire|do)\b", low):
        return True
    if low in {"fin", "fin si", "fin pour", "endif", "endfor"}:
        return True
    if low.startswith(("retourner ", "return ")):
        return True

    keyword_hits = sum(1 for k in TECHNICAL_KEYWORDS if k in low.split() or k in low)
    if keyword_hits >= 2 and len(value) <= 120:
        return True

    return False


def has_protected_content(text: str, title: str = "") -> bool:
    """Protection large : titre sensible ou plusieurs lignes techniques."""
    if is_protected_section_title(title):
        return True

    lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
    if not lines:
        return False

    protected_lines = sum(1 for ln in lines if is_technical_line(ln))

    if protected_lines >= 2:
        return True

    if protected_lines >= 1 and len(lines) <= 4:
        return True

    return False


def normalize_expose_h1_title(line: str) -> str:
    """
    Normalise les grandes parties d'exposé :
    I TITRE / I. TITRE / I) TITRE / I- TITRE → I- TITRE.
    """
    value = str(line or "").strip()
    match = ROMAN_H1_RE.match(value)
    if not match:
        return value.upper()

    roman = match.group(1).upper()
    title = match.group(2).strip()
    title = re.sub(r"\s+", " ", title)
    return f"{roman}- {title.upper()}"


def is_bullet_line(line: str) -> bool:
    return bool(BULLET_PREFIX_RE.match(str(line or "")))


def is_enumeration_line(line: str) -> bool:
    return bool(ENUMERATION_RE.match(str(line or "")))
