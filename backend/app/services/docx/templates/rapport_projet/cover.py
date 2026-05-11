"""
app/services/docx/templates/rapport_projet/cover.py
Cover rapport projet — version finale équilibrée.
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
    line_spacing=1.2,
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


def _space(doc, after=12):

    _cover_para(
        doc,
        "",
        space_after=after
    )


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

        # =================================================
        # HEADER
        # =================================================

        hcell = table.cell(0, i)

        p = hcell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.1

        run = p.add_run(headers[i])

        run.font.name = "Times New Roman"
        run.font.size = Pt(fs)
        run.font.bold = True

        # =================================================
        # VALUE
        # =================================================

        vcell = table.cell(1, i)

        p2 = vcell.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p2.paragraph_format.space_before = Pt(2)
        p2.paragraph_format.space_after = Pt(0)
        p2.paragraph_format.line_spacing = 1.15

        run2 = p2.add_run(values[i])

        run2.font.name = "Times New Roman"
        run2.font.size = Pt(fs)

    return table


# =========================================================
# MAIN
# =========================================================

def add_cover(doc, meta):

    # =====================================================
    # HEADER UNIVERSITE
    # =====================================================

    add_university_header(doc, meta)

    _space(doc, 8)

    # =====================================================
    # DEPARTEMENT
    # =====================================================

    if meta.get("departement"):

        _cover_para(
            doc,
            meta.get("departement").upper(),
            size=17,
            bold=True,
            space_after=8
        )

    # =====================================================
    # LABORATOIRE
    # =====================================================

    if meta.get("laboratoire"):

        _cover_para(
            doc,
            meta.get("laboratoire"),
            size=14,
            italic=True,
            space_after=14
        )

    # =====================================================
    # RAPPORT DE PROJET
    # =====================================================

    _cover_para(
        doc,
        "RAPPORT DE PROJET",
        size=18,
        bold=True,
        space_after=14
    )

    # =====================================================
    # THEME / TITRE
    # =====================================================

    titre = meta.get("theme") or meta.get("titre")

    if titre:

        CoverTableManager.create_theme_box(
            doc,
            titre.upper(),
            font_size=15
        )

    _space(doc, 16)

    # =====================================================
    # DESCRIPTION
    # =====================================================

    _cover_para(
        doc,
        "Rapport présenté en vue de la validation du projet académique",
        size=13,
        italic=True,
        space_after=16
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

    # =====================================================
    # MATRICULE
    # =====================================================

    if meta.get("matricule"):

        _cover_para(
            doc,
            f"Matricule : {meta.get('matricule')}",
            size=13,
            space_after=24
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
            "ENCADREUR",
            size=13,
            bold=True,
            space_after=6
        )

        _cover_para(
            doc,
            meta.get("encadreur"),
            size=13,
            space_after=18
        )

    # =====================================================
    # ESPACE FINAL
    # =====================================================

    _space(doc, 18)

    # =====================================================
    # ANNEE ACADEMIQUE
    # =====================================================

    if meta.get("annee_academique"):

        _cover_para(
            doc,
            f"Année Académique : {meta.get('annee_academique')}",
            size=13,
            bold=True,
            space_before=10,
            space_after=0
        )