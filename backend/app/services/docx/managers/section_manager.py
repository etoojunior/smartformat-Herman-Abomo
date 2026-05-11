import re

from .style_manager import add_heading, add_para
from .numbering_manager import to_roman


# =========================
# CHAPITRES
# =========================

CHAPTERS = [
    "introduction_generale",
    "revue_litterature",
    "materiel_methodes",
    "resultats_discussion",
    "conclusion_generale",
]

CHAPTER_TITLES = {
    "introduction_generale":    "INTRODUCTION GÉNÉRALE",
    "revue_litterature":        "REVUE DE LA LITTÉRATURE",
    "materiel_methodes":        "MATÉRIEL ET MÉTHODES",
    "resultats_discussion":     "RÉSULTATS ET DISCUSSION",
    "conclusion_generale":      "CONCLUSION GÉNÉRALE, PERSPECTIVES ET RECOMMANDATIONS",
}


# =========================
# HELPERS
# =========================

def _is_subsection_3(line):
    return bool(re.match(r'^[\dIVXivx]+\.\d+\.\d+', line))


def _is_subsection_2(line):
    return bool(re.match(r'^[\dIVXivx]+\.\d+\b', line))


def _is_section_1(line):
    clean = line.strip()
    clean = re.sub(r'[\u200b\u200c\u200d\u200e\u200f\u2028\u2029\u00a0\ufeff]', '', clean)
    return bool(re.match(r'^[IVXivx]+\.\s+[A-Za-zÀ-ÿ]', clean))


def _fix_section_numbering(line, roman):
    line = line.strip()

    line = re.sub(
        r'[\u200b\u200c\u200d\u200e\u200f\u2028\u2029\u00a0\ufeff]',
        '',
        line
    )

    match = re.match(
        r'^([MDCLXVIivx\d]+)\.(\d+)(\.\d+)?\s*(.*)',
        line,
        re.IGNORECASE
    )

    if match:
        section_num = match.group(2)
        sub = match.group(3) or ""
        rest = match.group(4) or ""

        if sub:
            return f"{roman}.{section_num}{sub} {rest}"
        else:
            return f"{roman}.{section_num} {rest}"

    return line


def _fix_main_section(line, roman):
    match = re.match(r'^([IVXivx]+)\.\s+(.*)', line)

    if match:
        rest = match.group(2)
        return f"{roman}. {rest.strip().upper()}"

    return line


# =========================
# CONTENU PRINCIPAL
# =========================

def add_main_content(doc, content):

    for chapter_num, chapter_key in enumerate(CHAPTERS, start=1):
        roman = to_roman(chapter_num)

        default_title = CHAPTER_TITLES.get(
            chapter_key,
            chapter_key.replace('_', ' ').upper()
        )

        chapter_title = f"CHAPITRE {roman} : {default_title}"

        add_heading(doc, chapter_title, level=1)

        txt = content.get(chapter_key, "")

        if not txt.strip():
            add_para(doc, "[Contenu à rédiger]")
        else:
            for line in txt.split("\n"):
                line = line.strip()

                if not line:
                    continue

                if _is_subsection_3(line):
                    fixed = _fix_section_numbering(line, roman)
                    add_heading(doc, fixed, level=3)

                elif _is_subsection_2(line):
                    fixed = _fix_section_numbering(line, roman)
                    add_heading(doc, fixed, level=2)

                elif _is_section_1(line):
                    fixed = _fix_main_section(line, roman)
                    add_heading(doc, fixed, level=1)

                else:
                    add_para(doc, line)

        if chapter_num < len(CHAPTERS):
            doc.add_page_break()