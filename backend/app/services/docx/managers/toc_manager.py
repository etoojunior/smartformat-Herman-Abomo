from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def add_toc(doc):
    p = doc.add_paragraph()
    p.style = "Normal"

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
    run._r.append(fld_end)


def force_update(doc):
    """
    Force Word à mettre à jour les champs
    à l'ouverture du document.
    """

    settings = doc.settings.element

    # éviter doublons
    for el in settings.findall(qn('w:updateFields')):
        settings.remove(el)

    upd = OxmlElement('w:updateFields')
    upd.set(qn('w:val'), 'true')

    settings.append(upd)