"""
app/services/docx/templates/memoire/cover.py
Cover mémoire style Université d’Ebolowa
"""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from ..shared.header import add_university_header
from ...managers.cover_table_manager import CoverTableManager


# =========================================================
# HELPERS
# =========================================================

def _cover_para(
    doc,
    text="",
    size=14,
    bold=False,
    italic=False,
    align=WD_ALIGN_PARAGRAPH.CENTER,
    space_before=0,
    space_after=5,
    line_spacing=1.1,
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


def _space(doc, after=6):
    _cover_para(doc, "", space_after=after)


# =========================================================
# MAIN
# =========================================================

def add_cover(doc, meta):

    # =====================================================
    # HEADER UNIVERSITE
    # =====================================================

    add_university_header(doc, meta)

    _space(doc, 4)

    # =====================================================
    # DEPARTEMENT FR
    # =====================================================

    departement = meta.get("departement")

    if departement:

        _cover_para(
            doc,
            departement.upper(),
            size=16,
            bold=True,
            space_after=2
        )

    # =====================================================
    # DEPARTEMENT EN
    # =====================================================

    departement_en = meta.get("departement_en")

    if departement_en:

        _cover_para(
            doc,
            departement_en.upper(),
            size=13,
            italic=True,
            space_after=8
        )

    # =====================================================
    # LABORATOIRE FR
    # =====================================================

    laboratoire = meta.get("laboratoire")

    if laboratoire:

        _cover_para(
            doc,
            laboratoire.upper(),
            size=13,
            space_after=2
        )

    # =====================================================
    # LABORATOIRE EN
    # =====================================================

    laboratoire_en = meta.get("laboratoire_en")

    if laboratoire_en:

        _cover_para(
            doc,
            laboratoire_en.upper(),
            size=11,
            italic=True,
            space_after=10
        )

    # =====================================================
    # TITRE MEMOIRE
    # =====================================================

    titre = meta.get("theme") or meta.get("titre")

    if titre:

        CoverTableManager.create_theme_box(
            doc,
            titre.upper(),
            font_size=14
        )

    _space(doc, 10)

    # =====================================================
    # MEMOIRE PRESENTE
    # =====================================================

    diplome = meta.get(
        "diplome",
        "Mémoire présenté en vue de l’obtention du diplôme de Master en Géosciences et Environnement"
    )

    _cover_para(
        doc,
        diplome,
        size=12,
        italic=True,
        space_after=6
    )

    # =====================================================
    # OPTION
    # =====================================================

    option = meta.get("option")

    if option:

        _cover_para(
            doc,
            f"Option : {option}",
            size=12,
            italic=True,
            space_after=3
        )

    # =====================================================
    # SPECIALITE
    # =====================================================

    specialite = meta.get("specialite")

    if specialite:

        _cover_para(
            doc,
            f"Spécialité : {specialite}",
            size=12,
            italic=True,
            space_after=10
        )

    # =====================================================
    # PAR
    # =====================================================

    _cover_para(
        doc,
        "Par",
        size=13,
        bold=True,
        space_after=5
    )

    # =====================================================
    # ETUDIANT
    # =====================================================

    etudiant = meta.get("etudiant")

    if etudiant:

        _cover_para(
            doc,
            etudiant,
            size=14,
            bold=True,
            space_after=3
        )

    # =====================================================
    # LICENCE / DIPLOME ENTREE
    # =====================================================

    diplome_entree = meta.get("diplome_entree")

    if diplome_entree:

        _cover_para(
            doc,
            diplome_entree,
            size=12,
            space_after=3
        )

    # =====================================================
    # MATRICULE
    # =====================================================

    matricule = meta.get("matricule")

    if matricule:

        _cover_para(
            doc,
            f"Matricule : {matricule}",
            size=12,
            space_after=10
        )

    # =====================================================
    # SOUS LA DIRECTION DE
    # =====================================================

    _cover_para(
        doc,
        "Sous la direction de",
        size=13,
        bold=True,
        space_after=5
    )

    # =====================================================
    # ENCADREUR
    # =====================================================

    encadreur = meta.get("encadreur")

    if encadreur:

        _cover_para(
            doc,
            encadreur,
            size=14,
            bold=True,
            space_after=3
        )

    # =====================================================
    # GRADE ENCADREUR
    # =====================================================

    grade = meta.get("grade_encadreur")

    if grade:

        _cover_para(
            doc,
            grade,
            size=12,
            italic=True,
            space_after=3
        )

    # =====================================================
    # UNIVERSITE ATTACHE
    # =====================================================

    universite = meta.get("universite_attache")

    if universite:

        _cover_para(
            doc,
            f"({universite})",
            size=11,
            italic=True,
            space_after=10
        )

    # =====================================================
    # ANNEE ACADEMIQUE
    # =====================================================

    annee = meta.get("annee_academique")

    if annee:

        _space(doc, 12)

        _cover_para(
            doc,
            f"Année académique {annee}",
            size=13,
            bold=True,
            space_after=0
        )