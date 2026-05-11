"""
app/services/docx/templates/demande/cover.py
Cover demande académique — conforme au document officiel FS-UEb.
Espace header réduit au minimum.
"""

from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from ..shared.header import add_university_header


def _cover_para(doc, text, size=12, bold=False, italic=False,
                space_before=0, space_after=2, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = Pt(14)
    if text:
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
    return p


def _para_two_col(doc, gauche, droite, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = Pt(14)

    pPr = p._p.get_or_add_pPr()
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    tab.set(qn("w:pos"), "9072")
    tabs.append(tab)
    pPr.append(tabs)

    run_gauche = p.add_run(gauche)
    run_gauche.font.name = "Times New Roman"
    run_gauche.font.size = Pt(size)
    run_gauche.bold = True

    p.add_run("\t")

    run_droite = p.add_run(droite)
    run_droite.font.name = "Times New Roman"
    run_droite.font.size = Pt(size)

    return p


def _remove_cell_borders(cell):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        border = OxmlElement(f"w:{side}")
        border.set(qn("w:val"), "none")
        tcBorders.append(border)
    tcPr.append(tcBorders)


def add_cover(doc, meta):

    meta_en_fr = dict(meta)
    meta_en_fr["header_order"] = "en_fr"
    add_university_header(doc, meta_en_fr)

    # Espace minimum après header
    _cover_para(doc, "", space_before=0, space_after=0)

    # Noms et prénoms (gauche) + Date et lieu (droite)
    etudiant = meta.get("etudiant", "")
    date_lieu = meta.get("date_lieu", "")

    if etudiant and date_lieu:
        _para_two_col(doc, etudiant, date_lieu)
    elif etudiant:
        _cover_para(doc, etudiant, size=12, bold=True)
    elif date_lieu:
        _cover_para(doc, date_lieu, size=12, align=WD_ALIGN_PARAGRAPH.RIGHT)

    # Infos étudiant
    if meta.get("matricule"):
        _cover_para(doc, f"Matricule : {meta.get('matricule')}", size=12)
    if meta.get("filiere"):
        _cover_para(doc, f"Filière : {meta.get('filiere')}", size=12)
    if meta.get("niveau"):
        _cover_para(doc, f"Niveau : {meta.get('niveau')}", size=12)
    if meta.get("email"):
        _cover_para(doc, f"Mail : {meta.get('email')}", size=12)
    if meta.get("tel"):
        _cover_para(doc, f"Tél : {meta.get('tel')}", size=12, space_after=8)

    # Destinataire
    if meta.get("destinataire"):
        dest = meta.get("destinataire")

        table = doc.add_table(rows=2, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.RIGHT

        for row in table.rows:
            for cell in row.cells:
                _remove_cell_borders(cell)

        cell_a = table.cell(0, 0)
        cell_a.width = Cm(5)
        p_a = cell_a.paragraphs[0]
        p_a.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_a.paragraph_format.space_before = Pt(6)
        p_a.paragraph_format.space_after = Pt(0)
        p_a.paragraph_format.line_spacing = Pt(14)
        run_a = p_a.add_run("À")
        run_a.font.name = "Times New Roman"
        run_a.font.size = Pt(12)
        run_a.bold = True

        cell_dest = table.cell(1, 0)
        cell_dest.width = Cm(5)
        p_dest = cell_dest.paragraphs[0]
        p_dest.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_dest.paragraph_format.space_before = Pt(0)
        p_dest.paragraph_format.space_after = Pt(6)
        p_dest.paragraph_format.line_spacing = Pt(14)
        run_dest = p_dest.add_run(dest)
        run_dest.font.name = "Times New Roman"
        run_dest.font.size = Pt(12)
        run_dest.bold = True

    # Objet
    if meta.get("objet"):
        _cover_para(doc, f"Objet : {meta.get('objet')}", size=12, bold=True, space_after=4)