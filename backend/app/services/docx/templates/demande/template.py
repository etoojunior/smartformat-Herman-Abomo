"""
app/services/docx/templates/demande/template.py
Template demande académique.
Rôle :
- Formule d'appel
- Corps de demande
- Formule de politesse
- Pièces jointes
- Signature
"""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


def _para(
    doc,
    text,
    size=12,
    bold=False,
    space_before=0,
    space_after=4,
    align=WD_ALIGN_PARAGRAPH.LEFT
):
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

    return p


def add_main_content(
    doc,
    content,
    meta=None,
    ordered_keys=None
):
    """
    ordered_keys est accepté pour compatibilité
    avec le pipeline dynamique DocumentBuilder,
    mais n'est pas utilisé ici car la structure
    d'une demande est fixe.
    """

    meta = meta or {}
    content = content or {}

    # =====================================================
    # FORMULE D'APPEL
    # =====================================================

    formule_appel = content.get("formule_appel") or meta.get("formule_appel", "")

    if not formule_appel and meta.get("destinataire"):

        dest = meta.get("destinataire", "")

        if "Monsieur" in dest:
            formule_appel = "Monsieur le Doyen,"

        elif "Madame" in dest:
            formule_appel = "Madame le Doyen,"

        else:
            formule_appel = "Monsieur / Madame,"

    if formule_appel:
        _para(
            doc,
            formule_appel,
            space_after=6
        )

    # =====================================================
    # CORPS
    # =====================================================

    corps = content.get("corps") or meta.get("corps", "")

    if corps:

        for ligne in corps.split("\n"):

            ligne = ligne.strip()

            if not ligne:
                continue

            p = doc.add_paragraph()

            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)

            # Interligne 1.5
            p.paragraph_format.line_spacing = Pt(18)

            run = p.add_run(ligne)

            run.font.name = "Times New Roman"
            run.font.size = Pt(12)

    _para(
        doc,
        "",
        space_before=4,
        space_after=4
    )

    # =====================================================
    # FORMULE DE POLITESSE
    # =====================================================

    formule = content.get("formule_politesse") or meta.get("formule_politesse") or (
        "Dans l'attente d'une suite favorable, "
        "veuillez agréer, Monsieur/Madame, "
        "l'expression de mes salutations distinguées."
    )

    _para(
        doc,
        formule,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=16
    )

    # =====================================================
    # PIÈCES JOINTES
    # =====================================================

    pieces_jointes = content.get("pieces_jointes") or meta.get("pieces_jointes", "")

    if pieces_jointes:

        _para(
            doc,
            "Pièces jointes :",
            bold=True,
            space_after=2
        )

        for pj in pieces_jointes.split("\n"):

            pj = pj.strip()

            if pj:

                _para(
                    doc,
                    f"- {pj}",
                    size=11,
                    space_after=1
                )

    _para(
        doc,
        "",
        space_before=4,
        space_after=4
    )

    # =====================================================
    # SIGNATURE
    # =====================================================

    _para(
        doc,
        "Signature",
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        space_after=2
    )

    signataire = content.get("signature") or meta.get("signature") or meta.get("etudiant", "")

    if signataire:

        _para(
            doc,
            signataire,
            size=12,
            bold=True,
            align=WD_ALIGN_PARAGRAPH.RIGHT
        )