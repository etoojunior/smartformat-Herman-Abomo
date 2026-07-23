from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


def add_toc(doc, fallback_entries=None):
    """Ajoute une table des matières Word.

    fallback_entries est inséré comme résultat visible du champ. Word le
    remplacera lors de la mise à jour des champs, mais le document n'apparaît
    plus vide dans les lecteurs qui n'actualisent pas automatiquement le TOC.
    """
    fallback_entries = [str(e).strip() for e in (fallback_entries or []) if str(e).strip()]

    p = doc.add_paragraph()
    p.style = "Normal"
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.widow_control = True

    run = p.add_run()

    # BEGIN
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')

    # INSTRUCTION
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = r'TOC \o "1-3" \h \z \u'

    # SEPARATE
    fld_separate = OxmlElement('w:fldChar')
    fld_separate.set(qn('w:fldCharType'), 'separate')

    # END
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_separate)

    if fallback_entries:
        for idx, entry in enumerate(fallback_entries):
            if idx:
                run.add_break()
            run.add_text(entry)

    run._r.append(fld_end)

    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)


def force_update(doc):
    """
    Force Word à mettre à jour les champs à l'ouverture du document.
    """

    settings = doc.settings.element

    # éviter doublons
    for el in settings.findall(qn('w:updateFields')):
        settings.remove(el)

    upd = OxmlElement('w:updateFields')
    upd.set(qn('w:val'), 'true')

    settings.append(upd)
