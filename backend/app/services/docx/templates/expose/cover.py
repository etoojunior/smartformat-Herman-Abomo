"""
app/services/docx/templates/expose/cover.py
Cover expose — police et aeration adaptatives selon nombre de membres.
Aeration complete depuis l'en-tete jusqu'a l'annee academique.
"""

from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from ..shared.header import add_university_header
from ...managers.cover_table_manager import CoverTableManager


def _cover_para(doc, text, size=14, bold=False, italic=False,
                space_before=0, space_after=6, align=WD_ALIGN_PARAGRAPH.CENTER):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    p.paragraph_format.line_spacing = Pt(size + 4)
    if text:
        run = p.add_run(text)
        run.font.name   = "Times New Roman"
        run.font.size   = Pt(size)
        run.font.bold   = bold
        run.font.italic = italic
    return p


def _espace(doc, hauteur):
    """Paragraphe vide d'une hauteur fixe en points."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(0)
    p.paragraph_format.line_spacing = Pt(max(hauteur, 4))
    return p


def _normaliser_membres(membres):
    if not membres:
        return [], 0
    if isinstance(membres, str):
        lignes  = [l.strip() for l in membres.split("\n") if l.strip()]
        membres = [{"nom": ligne, "matricule": "", "filiere": ""} for ligne in lignes]
    if not isinstance(membres, list):
        return [], 0
    return membres, len(membres)


def add_cover(doc, meta):
    """Genere la cover expose."""

    # ── En-tete bilingue ──
    add_university_header(doc, meta)

    membres, nb = _normaliser_membres(meta.get("membres", []))

    # ── Police et aeration adaptatives selon nombre de membres ──
    if nb <= 1:
        sp = 20;  fs = 18
    elif nb <= 3:
        sp = 16;  fs = 16
    elif nb <= 6:
        sp = 12;  fs = 14
    elif nb <= 8:
        sp = 8;   fs = 13
    else:
        sp = 6;   fs = 12

    # Espace apres l'en-tete (depuis le departement/header)
    _espace(doc, sp)

    # ── UE (optionnel) ──
    if meta.get("ue"):
        _cover_para(doc, f"UE : {meta.get('ue')}", size=fs,
                    italic=True,
                    space_before=0,
                    space_after=max(sp // 2, 4))

    # ── Titre EXPOSE ACADEMIQUE ──
    _cover_para(doc, "EXPOSE ACADEMIQUE", size=fs, bold=True,
                space_before=0,
                space_after=sp)

    # ── Theme dans cadre bleu ──
    if meta.get("theme"):
        CoverTableManager.create_theme_box(
            doc, f"Theme : {meta.get('theme')}", font_size=fs)
        _espace(doc, sp)

    # ── Bloc membres ──
    if nb >= 2:
        if meta.get("groupe"):
            _cover_para(doc, f"GROUPE N{meta.get('groupe')}", size=fs,
                        bold=True,
                        space_before=0,
                        space_after=max(sp // 2, 4))
        _cover_para(doc, "MEMBRES DU GROUPE", size=fs, bold=True,
                    space_before=0,
                    space_after=max(sp // 2, 4))
        CoverTableManager.create_members_table(doc, membres, font_size=fs)
        _espace(doc, sp)

    elif nb == 1:
        m = membres[0]
        _cover_para(doc, f"Realise par : {m.get('nom', '')}", size=fs,
                    bold=True,
                    space_before=0,
                    space_after=max(sp // 2, 6))

        if m.get("matricule"):
            _cover_para(doc, f"Matricule : {m.get('matricule')}", size=fs,
                        space_before=0,
                        space_after=max(sp // 3, 4))

        if m.get("filiere"):
            _cover_para(doc, f"Filiere : {m.get('filiere')}", size=fs,
                        space_before=0,
                        space_after=max(sp // 3, 4))

        if meta.get("niveau"):
            _cover_para(doc, f"Niveau : {meta.get('niveau')}", size=fs,
                        space_before=0,
                        space_after=max(sp // 3, 4))

        if meta.get("filiere") and not m.get("filiere"):
            _cover_para(doc, f"Filiere : {meta.get('filiere')}", size=fs,
                        space_before=0,
                        space_after=max(sp // 3, 4))

        _espace(doc, sp)

    elif meta.get("etudiant"):
        _cover_para(doc, f"Presente par : {meta.get('etudiant')}", size=fs,
                    space_before=0,
                    space_after=sp)

    # ── Enseignant — aligne a droite ──
    if meta.get("enseignant"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(sp)
        p.paragraph_format.line_spacing = Pt(fs + 4)
        p.paragraph_format.right_indent = Cm(1.5)
        run = p.add_run(f"Enseignant(e) : {meta.get('enseignant')}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(fs)

    # Espace avant annee academique
    _espace(doc, sp * 6)

    # ── Annee academique dans cadre bleu ──
    if meta.get("annee_academique"):
        CoverTableManager.add_annee_academique(
            doc,
            meta.get("annee_academique"),
            font_size=fs
        )