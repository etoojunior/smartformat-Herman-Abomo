"""
app/services/docx/templates/demande/template.py
Template demande académique.
Rôle : Formule d'appel, corps, politesse, pièces jointes, signature.
"""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


def _para(doc, text, size=12, bold=False,
          space_before=0, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT):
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


def add_main_content(doc, content, meta=None):

    # Formule d'appel
    formule_appel = content.get("formule_appel", "")
    if not formule_appel and meta and meta.get("destinataire"):
        dest = meta.get("destinataire", "")
        if "Monsieur" in dest:
            formule_appel = "Monsieur le Doyen,"
        elif "Madame" in dest:
            formule_appel = "Madame le Doyen,"
        else:
            formule_appel = "Monsieur / Madame,"

    if formule_appel:
        _para(doc, formule_appel, space_after=6)

    # Corps (interligne 1,5 = 18pt)
    corps = content.get("corps", "")
    if corps:
        for ligne in corps.split("\n"):
            ligne = ligne.strip()
            if ligne:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = Pt(18)
                run = p.add_run(ligne)
                run.font.name = "Times New Roman"
                run.font.size = Pt(12)

    _para(doc, "", space_before=4, space_after=4)

    # Formule de politesse
    formule = content.get(
        "formule_politesse",
        "Dans l'attente d'une suite favorable, veuillez agréer, "
        "Monsieur/Madame, l'expression de mes salutations distinguées."
    )
    _para(doc, formule, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=16)

    # Pièces jointes (avec tirets)
    if content.get("pieces_jointes"):
        _para(doc, "Pièces jointes :", bold=True, space_after=2)
        for pj in content.get("pieces_jointes", "").split("\n"):
            pj = pj.strip()
            if pj:
                _para(doc, f"- {pj}", size=11, space_after=1)

    _para(doc, "", space_before=4, space_after=4)

    # Signature
    _para(doc, "Signature", align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=2)

    signataire = content.get("signature", "")
    if not signataire and meta:
        signataire = meta.get("etudiant", "")
    if signataire:
        _para(doc, signataire, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT)