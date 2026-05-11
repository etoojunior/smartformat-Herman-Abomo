"""
app/services/docx/templates/rapport_stage/cover.py
Cover rapport stage — version aérée et professionnelle.
"""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from ..shared.header import add_university_header
from ...managers.cover_table_manager import CoverTableManager


# =========================================================
# HELPERS
# =========================================================

def _cover_para(
    doc,
    text="",
    size=15,
    bold=False,
    italic=False,
    align=WD_ALIGN_PARAGRAPH.CENTER,
    space_before=0,
    space_after=8,
    line_spacing=1.25,
):

    p = doc.add_paragraph()

    p.alignment = align

    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing

    if text:

        run = p.add_run(text)

        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic

    return p


def _space(doc, after=14):
    _cover_para(doc, "", space_after=after)


def _dual_supervisors(doc, gauche, droite, fs=13):

    table = doc.add_table(rows=2, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    CoverTableManager.remove_table_borders(table)

    headers = [
        "ENCADREUR ACADÉMIQUE",
        "ENCADREUR PROFESSIONNEL"
    ]

    values = [
        gauche,
        droite
    ]

    for i in range(2):

        hcell = table.cell(0, i)

        p = hcell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        run = p.add_run(headers[i])
        run.font.name = "Times New Roman"
        run.font.size = Pt(fs)
        run.font.bold = True

        p.paragraph_format.space_after = Pt(4)

        vcell = table.cell(1, i)

        p2 = vcell.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER

        run2 = p2.add_run(values[i])
        run2.font.name = "Times New Roman"
        run2.font.size = Pt(fs)

    return table


# =========================================================
# MAIN
# =========================================================

def add_cover(doc, meta):

    add_university_header(doc, meta)

    _space(doc, 8)

    # =====================================================
    # DEPARTEMENT
    # =====================================================

    if meta.get("departement"):

        _cover_para(
            doc,
            meta.get("departement").upper(),
            size=18,
            bold=True,
            space_after=20
        )

    # =====================================================
    # RAPPORT DE STAGE
    # =====================================================

    CoverTableManager.create_theme_box(
        doc,
        "RAPPORT DE STAGE",
        font_size=15
    )

    _space(doc, 22)

    # =====================================================
    # ENTREPRISE
    # =====================================================

    if meta.get("entreprise"):

        _cover_para(
            doc,
            f"Stage effectué à : {meta.get('entreprise')}",
            size=13,
            italic=True,
            space_after=14
        )

    # =====================================================
    # PERIODE
    # =====================================================

    if meta.get("periode"):

        _cover_para(
            doc,
            f"Période : {meta.get('periode')}",
            size=13,
            italic=True,
            space_after=20
        )

    # =====================================================
    # ETUDIANT
    # =====================================================

    if meta.get("etudiant"):

        _cover_para(
            doc,
            meta.get("etudiant"),
            size=16,
            bold=True,
            space_after=6
        )

    if meta.get("matricule"):

        _cover_para(
            doc,
            f"Matricule : {meta.get('matricule')}",
            size=13,
            space_after=22
        )

    # =====================================================
    # ENCADREURS
    # =====================================================

    encadreur_acad = meta.get("encadreur_academique")
    encadreur_prof = meta.get("encadreur_professionnel")

    if encadreur_acad and encadreur_prof:

        _dual_supervisors(
            doc,
            encadreur_acad,
            encadreur_prof,
            fs=13
        )

    elif meta.get("encadreur"):

        _cover_para(
            doc,
            "Encadreur",
            size=13,
            bold=True,
            space_after=6
        )

        _cover_para(
            doc,
            meta.get("encadreur"),
            size=13,
            space_after=20
        )

    _space(doc, 24)

    # =====================================================
    # ANNEE ACADEMIQUE
    # =====================================================

    if meta.get("annee_academique"):

        _cover_para(
            doc,
            f"Année Académique : {meta.get('annee_academique')}",
            size=13,
            bold=True,
            space_before=25,
            space_after=0
        )