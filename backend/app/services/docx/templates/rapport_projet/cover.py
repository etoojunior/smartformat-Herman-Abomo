"""
Cover rapport de projet — patch cover uniquement.
- Aucun changement sur le moteur DOCX.
- Une seule personne = PRÉSENTÉ PAR, sans tableau groupe.
- Deux personnes ou plus = MEMBRES DU GROUPE.
- Encadreur principal / co-encadreur : deux colonnes si les deux existent, sinon bloc centré.
"""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from ..shared.header import add_university_header
from ..shared.cover_utils import (
    safe_text as _safe_text,
    format_departement,
    add_supervisor_block,
)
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


def _normaliser_membres(membres, default_filiere=""):
    if not membres:
        return []
    if isinstance(membres, str):
        lignes = [l.strip() for l in membres.replace(";", "\n").split("\n") if l.strip()]
        membres = [{"nom": ligne, "matricule": "", "filiere": default_filiere} for ligne in lignes]
    if not isinstance(membres, list):
        return []

    out = []
    for item in membres:
        if isinstance(item, dict):
            nom = _text(item, "nom", "name", "etudiant")
            matricule = _text(item, "matricule")
            filiere = _text(item, "filiere", "filière") or default_filiere
        else:
            nom, matricule, filiere = _safe_text({"v": item}, "v"), "", default_filiere
        if nom or matricule:
            out.append({"nom": nom, "matricule": matricule, "filiere": filiere})
    return out


def _student_from_meta(meta, default_filiere=""):
    nom = _text(meta, "etudiant", "auteur", "nom_complet", "presenter", "présenté_par", "presente_par")
    matricule = _text(meta, "matricule")
    filiere = _text(meta, "filiere", "filière") or default_filiere
    if nom or matricule:
        return {"nom": nom, "matricule": matricule, "filiere": filiere}
    return None


def _details(doc, meta, fs=12):
    filiere = _text(meta, "filiere", "filière")
    niveau = _text(meta, "niveau")
    if filiere:
        _cover_para(doc, f"Filière : {filiere}", size=fs, italic=True, space_after=4)
    if niveau:
        _cover_para(doc, f"Niveau : {niveau}", size=fs, italic=True, space_after=10)


def _add_individual(doc, member, fs=13):
    if not member:
        return
    _space(doc, 5)
    _cover_para(doc, "PRÉSENTÉ PAR", size=fs, bold=True, space_after=7)
    if member.get("nom"):
        _cover_para(doc, member.get("nom"), size=14, bold=True, space_after=4)
    if member.get("matricule"):
        _cover_para(doc, f"Matricule : {member.get('matricule')}", size=11, space_after=8)


def add_cover(doc, meta):
    meta = meta or {}
    add_university_header(doc, meta)
    _space(doc, 7)

    departement = _text(meta, "departement")
    if departement:
        _cover_para(doc, format_departement(departement), size=15, bold=True, space_after=12)

    _cover_para(doc, "RAPPORT DE PROJET", size=17, bold=True, space_after=14)

    titre = _text(meta, "theme", "thème", "titre", "sujet")
    if titre:
        CoverTableManager.create_theme_box(doc, f"THÈME : {titre}", font_size=13)
        _space(doc, 11)

    _details(doc, meta, fs=11)

    membres = _normaliser_membres(meta.get("membres", []), default_filiere=_text(meta, "filiere", "filière"))
    if not membres:
        single = _student_from_meta(meta, default_filiere=_text(meta, "filiere", "filière"))
        membres = [single] if single else []

    if len(membres) >= 2:
        _cover_para(doc, "MEMBRES DU GROUPE", size=12, bold=True, space_after=7)
        CoverTableManager.create_members_table(doc, membres, font_size=12)
        _space(doc, 8)
    elif len(membres) == 1:
        _add_individual(doc, membres[0], fs=12)

    encadreur = _with_grade(
        _text(meta, "encadreur", "encadreur_principal", "enseignant", "directeur"),
        _text(meta, "grade_encadreur", "grade_encadreur_principal"),
    )
    co_encadreur = _with_grade(
        _text(meta, "co_encadreur", "coencadreur", "co-encadreur", "co_directeur", "codirecteur"),
        _text(meta, "grade_co_encadreur", "grade_coencadreur"),
    )
    add_supervisor_block(doc, "Encadreur principal", encadreur, "Co-encadreur", co_encadreur, font_size=11)

    annee = _text(meta, "annee_academique", "année_academique", "annee_universitaire")
    if annee:
        CoverTableManager.add_annee_academique(doc, annee, font_size=12)
