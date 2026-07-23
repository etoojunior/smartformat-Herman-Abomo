"""
Cover exposé académique — charte faculté + adaptation prudente.
Ne modifie pas l'en-tête institutionnel : seule la présentation interne de la cover est gérée ici.
"""

from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

from ..shared.header import add_university_header
from ..shared.cover_utils import safe_text as _safe_text, format_departement
from ...managers.cover_table_manager import CoverTableManager


def _text(meta, *keys):
    return _safe_text(meta, *keys)


def _cover_para(
    doc,
    text="",
    size=14,
    bold=False,
    italic=False,
    space_before=0,
    space_after=6,
    align=WD_ALIGN_PARAGRAPH.CENTER,
    right_indent=None,
):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.12
    if right_indent is not None:
        pf.right_indent = Cm(right_indent)
    if text:
        run = p.add_run(str(text))
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
    return p


def _space(doc, height=8):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(max(height, 1))
    p.paragraph_format.line_spacing = 1
    return p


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
            matricule = _text(item, "matricule", "matricule_etudiant")
            filiere = _text(item, "filiere", "filière") or default_filiere
        else:
            nom = str(item or "").strip()
            matricule = ""
            filiere = default_filiere
        if nom or matricule:
            out.append({"nom": nom, "matricule": matricule, "filiere": filiere})
    return out


def _compact_values(doc, meta, fs, sp):
    """Affiche les petites infos utiles sans alourdir la cover."""
    niveau = _text(meta, "niveau")
    filiere = _text(meta, "filiere", "filière")
    if niveau or filiere:
        value = " — ".join(v for v in [niveau, filiere] if v)
        _cover_para(doc, value, size=max(fs - 2, 10), italic=True, space_after=max(sp // 3, 3))


def add_cover(doc, meta):
    meta = meta or {}

    add_university_header(doc, meta)

    membres = _normaliser_membres(meta.get("membres", []), default_filiere=_text(meta, "filiere", "filière"))
    nb = len(membres)

    # Adaptation selon volume. On préfère compacter plutôt que couper le contenu.
    if nb <= 1:
        sp, fs = 16, 16
    elif nb <= 3:
        sp, fs = 12, 15
    elif nb <= 6:
        sp, fs = 9, 13
    elif nb <= 10:
        sp, fs = 6, 12
    else:
        sp, fs = 4, 11

    _space(doc, sp)

    departement = _text(meta, "departement")
    if departement:
        _cover_para(doc, format_departement(departement), size=max(fs - 1, 11), bold=True, space_after=max(sp // 2, 3))

    ue = _text(meta, "ue", "matiere", "matière", "module", "cours")
    if ue:
        _cover_para(doc, f"UE : {ue}", size=fs, italic=True, space_after=max(sp // 2, 3))

    _cover_para(doc, "EXPOSÉ ACADÉMIQUE", size=fs + 1, bold=True, space_after=sp)

    theme = _text(meta, "theme", "thème", "titre", "sujet")
    if theme:
        CoverTableManager.create_theme_box(doc, f"THÈME : {theme}", font_size=fs)
        _space(doc, sp)

    if nb >= 2:
        groupe = _text(meta, "groupe", "numero_groupe", "num_groupe")
        if groupe:
            groupe = groupe.replace("N°", "").replace("Nº", "").replace("N", "").strip()
            _cover_para(doc, f"GROUPE N° {groupe}", size=fs, bold=True, space_after=max(sp // 2, 3))

        _compact_values(doc, meta, fs, sp)
        _cover_para(doc, "MEMBRES DU GROUPE", size=fs, bold=True, space_after=max(sp // 2, 3))
        CoverTableManager.create_members_table(doc, membres, font_size=fs)
        _space(doc, sp)

    elif nb == 1:
        m = membres[0]
        _cover_para(doc, "PRÉSENTÉ PAR", size=max(fs - 1, 11), bold=True, space_after=max(sp // 2, 5))
        _cover_para(doc, m.get('nom', ''), size=fs, bold=True, space_after=max(sp // 3, 3))
        if m.get("matricule"):
            _cover_para(doc, f"Matricule : {m.get('matricule')}", size=max(fs - 1, 10), space_after=4)
        filiere = m.get("filiere") or _text(meta, "filiere", "filière")
        if filiere:
            _cover_para(doc, f"Filière : {filiere}", size=max(fs - 1, 10), space_after=3)
        if _text(meta, "niveau"):
            _cover_para(doc, f"Niveau : {_text(meta, 'niveau')}", size=max(fs - 1, 10), space_after=3)
        _space(doc, sp)

    elif _text(meta, "etudiant"):
        _cover_para(doc, "PRÉSENTÉ PAR", size=max(fs - 1, 11), bold=True, space_after=max(sp // 2, 5))
        _cover_para(doc, _text(meta, 'etudiant'), size=fs, bold=True, space_after=max(sp // 3, 3))
        if _text(meta, "matricule"):
            _cover_para(doc, f"Matricule : {_text(meta, 'matricule')}", size=max(fs - 1, 10), space_after=4)
        _compact_values(doc, meta, fs, sp)
        _space(doc, sp)

    enseignant = _text(meta, "enseignant", "professeur", "charge_cours", "chargé_cours", "encadreur")
    if enseignant:
        _cover_para(doc, "ENSEIGNANT", size=max(fs - 1, 11), bold=True, space_after=max(sp // 3, 4))
        _cover_para(doc, enseignant, size=max(fs, 11), space_after=sp)

    if _text(meta, "annee_academique", "année_academique", "annee_universitaire"):
        CoverTableManager.add_annee_academique(
            doc,
            _text(meta, "annee_academique", "année_academique", "annee_universitaire"),
            font_size=max(fs, 11),
        )
