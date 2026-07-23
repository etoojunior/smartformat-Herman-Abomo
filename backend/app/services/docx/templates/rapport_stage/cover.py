"""Cover rapport de stage — patch cover uniquement : aération + encadreurs propres."""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from ..shared.header import add_university_header
from ..shared.cover_utils import safe_text as _safe_text, format_departement, add_supervisor_block
from ...managers.cover_table_manager import CoverTableManager


def _text(meta, *keys):
    return _safe_text(meta, *keys)


def _with_grade(name, grade=""):
    name = str(name or "").strip()
    grade = str(grade or "").strip()
    if not name:
        return ""
    if grade and not name.lower().startswith(grade.lower()):
        return f"{grade} {name}"
    return name


def _cover_para(doc, text="", size=13, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=8, line_spacing=1.14):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if text:
        run = p.add_run(str(text))
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
    return p


def _space(doc, after=10):
    _cover_para(doc, "", space_after=after)


def _student_block(doc, meta, fs=12):
    etudiant = _text(meta, "etudiant", "auteur", "nom_complet")
    if etudiant:
        _cover_para(doc, "PRÉSENTÉ PAR", size=fs, bold=True, space_after=7)
        _cover_para(doc, etudiant, size=fs + 2, bold=True, space_after=4)
    if _text(meta, "matricule"):
        _cover_para(doc, f"Matricule : {_text(meta, 'matricule')}", size=fs, space_after=6)

    filiere = _text(meta, "filiere", "filière")
    niveau = _text(meta, "niveau")
    if filiere:
        _cover_para(doc, f"Filière : {filiere}", size=max(fs - 1, 10), italic=True, space_after=3)
    if niveau:
        _cover_para(doc, f"Niveau : {niveau}", size=max(fs - 1, 10), italic=True, space_after=9)


def add_cover(doc, meta):
    meta = meta or {}
    add_university_header(doc, meta)
    _space(doc, 7)

    departement = _text(meta, "departement")
    if departement:
        _cover_para(doc, format_departement(departement), size=15, bold=True, space_after=12)

    _cover_para(doc, "RAPPORT DE STAGE", size=17, bold=True, space_after=14)

    theme = _text(meta, "theme", "thème", "titre", "sujet")
    if theme:
        CoverTableManager.create_theme_box(doc, f"THÈME : {theme}", font_size=13)
        _space(doc, 10)

    entreprise = _text(meta, "entreprise", "entreprise_accueil", "structure_accueil")
    if entreprise:
        _cover_para(doc, f"Stage effectué à : {entreprise}", size=11, italic=True, space_after=5)
    lieu_stage = _text(meta, "lieu_stage", "lieu")
    if lieu_stage:
        _cover_para(doc, f"Lieu du stage : {lieu_stage}", size=11, italic=True, space_after=5)
    periode = _text(meta, "periode", "période")
    if periode:
        _cover_para(doc, f"Période du stage : {periode}", size=11, italic=True, space_after=11)

    _student_block(doc, meta, fs=12)

    encadreur_acad = _with_grade(
        _text(meta, "encadreur_academique", "encadreur_académique", "tuteur_academique"),
        _text(meta, "grade_encadreur_academique", "grade_tuteur_academique"),
    )
    encadreur_prof = _with_grade(
        _text(meta, "encadreur_professionnel", "maitre_stage", "maître_stage", "tuteur_professionnel"),
        _text(meta, "grade_encadreur_professionnel", "grade_maitre_stage", "grade_tuteur_professionnel"),
    )
    encadreur = _with_grade(_text(meta, "encadreur"), _text(meta, "grade_encadreur"))

    if encadreur_acad or encadreur_prof:
        add_supervisor_block(doc, "Encadreur académique", encadreur_acad, "Encadreur professionnel", encadreur_prof, font_size=11)
    else:
        add_supervisor_block(doc, "Encadreur", encadreur, "", "", font_size=11)

    annee = _text(meta, "annee_academique", "annee_universitaire")
    if annee:
        CoverTableManager.add_annee_academique(doc, annee, font_size=12)
