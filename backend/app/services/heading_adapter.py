
"""Outils d'adaptation des titres à la structure réelle de l'utilisateur."""

import re
import unicodedata

ROMAN_VALUES = {
    "I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000,
}


def to_roman(value: int) -> str:
    value = int(value or 1)
    pairs = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ]
    out = []
    for n, sym in pairs:
        while value >= n:
            out.append(sym)
            value -= n
    return "".join(out) or "I"


def roman_to_int(value: str):
    value = str(value or "").upper().strip()
    if not value:
        return None
    total, prev = 0, 0
    for ch in reversed(value):
        n = ROMAN_VALUES.get(ch)
        if n is None:
            return None
        if n < prev:
            total -= n
        else:
            total += n
            prev = n
    return total or None


def parse_number(value: str):
    value = str(value or "").strip()
    if value.isdigit():
        return int(value)
    return roman_to_int(value)


def clean_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip())


def strip_accents(text: str) -> str:
    value = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in value if not unicodedata.combining(c))


def parse_chapter_heading(text: str):
    """Retourne (num_int, title) si le texte est CHAPITRE n : titre."""
    value = clean_spaces(text)
    m = re.match(r"^CHAPITRE\s+([IVXLCDMivxlcdm]+|\d+)\s*[:\.\-–—]?\s*(.*)$", value, re.I)
    if not m:
        return None, ""
    num = parse_number(m.group(1))
    title = clean_spaces(m.group(2))
    return num, title


def normalize_chapter_heading(text: str, fallback_num: int = 1) -> tuple[str, str]:
    """Normalise CHAPITRE 1 : TITRE → CHAPITRE I : TITRE."""
    num, title = parse_chapter_heading(text)
    if num is None:
        num = fallback_num
        title = clean_spaces(re.sub(r"^CHAPITRE\s+", "", str(text or ""), flags=re.I))
    if not title:
        title = ""
    roman = to_roman(num)
    title = title.upper()
    return f"CHAPITRE {roman}" + (f" : {title}" if title else ""), roman


def normalize_expose_h1(text: str) -> str:
    value = clean_spaces(text)
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})(?:\s*[-\.\)]\s*|\s+)(.+)$", value)
    if not m:
        return value.upper()
    return f"{m.group(1).upper()}- {clean_spaces(m.group(2)).upper()}"


def normalize_subheading(text: str, current_roman: str | None, doc_type: str) -> str:
    """Harmonise 2.1 / 2.1.1 en II.1 / II.1.1 selon le chapitre courant."""
    value = clean_spaces(text)
    if not value or doc_type in {"expose", "demande"}:
        return value
    if not current_roman:
        return value

    # I.1 / II.1 / III.1 : quand l'utilisateur a déjà donné un parent romain,
    # on le respecte. On ne remplace pas II.1 par I.1 sous prétexte que le
    # chapitre courant est CHAPITRE I. C'était la cause des sous-titres mémoire
    # mal ordonnés.
    m = re.match(r"^([IVXLCDMivxlcdm]+)\.(\d+(?:\.\d+)*)\.?\s*(.*)$", value)
    if m:
        parent = m.group(1).upper()
        rest_nums = m.group(2)
        title = clean_spaces(m.group(3))
        out = f"{parent}.{rest_nums}"
        return f"{out}. {title}" if title else out

    # 2.1. Titre / 2.1.1 Titre → II.1 Titre / II.1.1 Titre
    # Ici seulement, le parent numérique est adapté au chapitre courant.
    m = re.match(r"^(\d+)\.(\d+(?:\.\d+)*)\.?\s*(.*)$", value)
    if m:
        rest_nums = m.group(2)
        title = clean_spaces(m.group(3))
        out = f"{current_roman}.{rest_nums}"
        return f"{out}. {title}" if title else out

    # 1. Titre utilisé comme H2 dans un chapitre → I.1. Titre
    m = re.match(r"^(\d+)[\.)\-]\s+(.+)$", value)
    if m:
        return f"{current_roman}.{m.group(1)}. {clean_spaces(m.group(2))}"

    return value


def is_chapter_heading(text: str) -> bool:
    return parse_chapter_heading(text)[0] is not None


def extract_section_title_marker(text: str):
    """Extrait [SECTION_TITLE] et retourne (titre, texte_sans_marker)."""
    lines = str(text or "").splitlines()
    if lines and lines[0].startswith("[SECTION_TITLE]"):
        title = lines[0].replace("[SECTION_TITLE]", "", 1).strip()
        return title, "\n".join(lines[1:]).strip()
    return "", str(text or "").strip()
