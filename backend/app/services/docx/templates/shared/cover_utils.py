"""Utilitaires légers pour les covers SmartFormat.

Ces helpers sont volontairement limités aux pages de garde : ils ne touchent pas
au moteur DOCX, au parser, aux tableaux, aux figures ni au corps du document.
"""

import re
import unicodedata

_FRAGMENT_BLACKLIST = {
    "ticipatif",
    "ents",
    "par",
    "réalisé par",
    "realise par",
    "présenté par",
    "presente par",
    "sous la direction de",
    "encadreur",
    "enseignant",
    "membres du groupe",
    "noms et prénoms",
    "noms et prenoms",
    "matricule",
    "filière",
    "filiere",
}

_LABEL_ONLY_RE = re.compile(
    r"^(par|présenté\s+par|presente\s+par|réalisé\s+par|realise\s+par|"
    r"sous\s+la\s+direction\s+de|encadré\s+par|encadre\s+par|"
    r"enseignant|encadreur|co[-\s]?encadreur|directeur)\s*:?$",
    re.IGNORECASE,
)


def _strip_accents(value: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", value)
        if unicodedata.category(c) != "Mn"
    )


def clean_cover_value(value):
    """Nettoie une valeur de cover et rejette les fragments parasites.

    Le but est d'éviter des sorties du type ``ticipatif`` ou ``ents`` sans
    bloquer des vrais noms courts, sigles, matricules ou départements.
    """
    if value is None:
        return ""
    text = str(value).replace("\u00a0", " ").strip()
    text = re.sub(r"\s+", " ", text)
    text = text.strip(" -*_•·:;,.\n\t")
    if not text:
        return ""

    normalized = _strip_accents(text).lower().strip()
    if normalized in _FRAGMENT_BLACKLIST:
        return ""
    if _LABEL_ONLY_RE.match(normalized):
        return ""

    # Fragments typiques issus d'une extraction mal alignée.
    if len(text) <= 4 and text.islower() and not re.search(r"\d", text):
        return ""
    if len(text) <= 8 and text.islower() and normalized.endswith(("tif", "ents")):
        return ""
    return text


def safe_text(meta, *keys):
    """Retourne la première valeur de cover exploitable."""
    if not isinstance(meta, dict):
        return ""
    for key in keys:
        value = clean_cover_value(meta.get(key))
        if value:
            return value
    return ""


def format_departement(value: str) -> str:
    """Formate un champ département sans hardcoder la discipline.

    Exemples :
    - ``Informatique`` -> ``DÉPARTEMENT D'INFORMATIQUE``
    - ``Biotechnologie`` -> ``DÉPARTEMENT DE BIOTECHNOLOGIE``
    - ``Département d'Informatique`` -> ``DÉPARTEMENT D'INFORMATIQUE``
    - ``du Nyong et So'o`` -> ``DÉPARTEMENT DU NYONG ET SO'O``
    """
    text = clean_cover_value(value)
    if not text:
        return ""

    upper = text.upper()
    normalized = _strip_accents(text).lower().strip()
    if normalized.startswith("departement"):
        return upper

    # L'utilisateur peut saisir directement "du...", "de la...", "des...".
    if normalized.startswith(("d'", "de ", "du ", "des ", "de la ", "de l'")):
        return f"DÉPARTEMENT {upper}"

    first = normalized[:1]
    if first in {"a", "e", "i", "o", "u", "y"}:
        return f"DÉPARTEMENT D'{upper}"
    return f"DÉPARTEMENT DE {upper}"


# -----------------------------
# Layout helpers cover only
# -----------------------------
def add_center_paragraph(doc, text="", size=12, bold=False, italic=False, space_before=0, space_after=6):
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.12
    if text:
        run = p.add_run(str(text))
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
    return p


def add_cover_space(doc, height=8):
    return add_center_paragraph(doc, "", space_after=max(height, 1))


def add_supervisor_block(doc, left_label, left_value, right_label="", right_value="", font_size=12):
    """Affiche les encadreurs proprement sur la cover.

    - 2 colonnes uniquement si les deux valeurs existent ;
    - une seule valeur => bloc centré ;
    - aucune colonne vide.
    """
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
    from app.services.docx.managers.cover_table_manager import CoverTableManager

    left_value = clean_cover_value(left_value)
    right_value = clean_cover_value(right_value)
    if not left_value and not right_value:
        return None

    if left_value and right_value:
        add_cover_space(doc, 7)
        table = doc.add_table(rows=2, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        CoverTableManager.remove_table_borders(table)
        labels = [left_label.upper(), right_label.upper()]
        values = [left_value, right_value]
        for col in range(2):
            for row in range(2):
                cell = table.cell(row, col)
                cell.width = Cm(7.6)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                CoverTableManager.set_cell_padding(cell, 45)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0 if row else 3)
                p.paragraph_format.line_spacing = 1.05
                run = p.add_run(labels[col] if row == 0 else values[col])
                run.font.name = "Times New Roman"
                run.font.size = Pt(font_size if row == 0 else font_size)
                run.font.bold = row == 0
        add_cover_space(doc, 8)
        return table

    label = left_label if left_value else right_label
    value = left_value or right_value
    add_cover_space(doc, 7)
    add_center_paragraph(doc, label.upper(), size=font_size, bold=True, space_after=3)
    add_center_paragraph(doc, value, size=font_size, space_after=8)
    return True
