"""Cover mémoire — patch cover uniquement : aération + directeur/co-directeur."""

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


def _cover_para(doc, text="", size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=7, line_spacing=1.12):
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


def _space(doc, after=8):
    _cover_para(doc, "", space_after=after)


def _small_info(doc, label, value, fs=11):
    if value:
        _cover_para(doc, f"{label} : {value}", size=fs, italic=True, space_after=4)


def add_cover(doc, meta):
    meta = meta or {}
    meta = dict(meta)
    meta.setdefault("header_style", "memoire")
    add_university_header(doc, meta)
    _space(doc, 5)

    departement = _text(meta, "departement")
    if departement:
        _cover_para(doc, format_departement(departement), size=14, bold=True, space_after=3)
    if _text(meta, "departement_en"):
        _cover_para(doc, _text(meta, "departement_en").upper(), size=10, italic=True, space_after=7)

    _cover_para(doc, "MÉMOIRE", size=16, bold=True, space_after=11)

    titre = _text(meta, "theme", "thème", "titre", "sujet")
    if titre:
        CoverTableManager.create_theme_box(doc, f"THÈME : {titre}", font_size=12)
        _space(doc, 9)

    diplome = _text(meta, "diplome", "diplôme")
    if diplome:
        _cover_para(doc, "Présenté en vue de l'obtention du diplôme de :", size=11, italic=True, space_after=3)
        _cover_para(doc, diplome, size=11, bold=False, space_after=6)

    _small_info(doc, "Option", _text(meta, "option"), fs=10)
    _small_info(doc, "Spécialité", _text(meta, "specialite", "spécialité"), fs=10)
    _small_info(doc, "Filière", _text(meta, "filiere", "filière"), fs=10)
    _small_info(doc, "Niveau", _text(meta, "niveau"), fs=10)

    etudiant = _text(meta, "etudiant", "auteur", "nom_complet")
    if etudiant:
        _space(doc, 4)
        _cover_para(doc, "PRÉSENTÉ PAR", size=11, bold=True, space_after=5)
        _cover_para(doc, etudiant, size=13, bold=True, space_after=3)
    if _text(meta, "matricule"):
        _cover_para(doc, f"Matricule : {_text(meta, 'matricule')}", size=10, space_after=7)

    encadreur = _with_grade(_text(meta, "encadreur", "directeur_memoire"), _text(meta, "grade_encadreur"))
    co_encadreur = _with_grade(_text(meta, "co_encadreur", "co-directeur", "codirecteur"), _text(meta, "grade_co_encadreur"))
    add_supervisor_block(doc, "Directeur / Encadreur", encadreur, "Co-directeur / Co-encadreur", co_encadreur, font_size=10)

    if _text(meta, "universite_attache"):
        _cover_para(doc, f"({_text(meta, 'universite_attache')})", size=9, italic=True, space_after=5)
    if _text(meta, "laboratoire"):
        _small_info(doc, "Laboratoire", _text(meta, "laboratoire"), fs=10)
    if _text(meta, "date_soutenance"):
        _small_info(doc, "Date de soutenance", _text(meta, "date_soutenance"), fs=10)

    annee = _text(meta, "annee_academique", "annee_universitaire")
    if annee:
        CoverTableManager.add_annee_academique(doc, annee, font_size=12)
