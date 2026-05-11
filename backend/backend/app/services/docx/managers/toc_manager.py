from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def add_toc(doc):
    p = doc.add_paragraph()
    run = p.add_run()

    b = OxmlElement('w:fldChar')
    b.set(qn('w:fldCharType'), 'begin')

    i = OxmlElement('w:instrText')
    i.set(qn('xml:space'), 'preserve')
    i.text = ' TOC \\o "1-3" \\h \\z \\u '

    e = OxmlElement('w:fldChar')
    e.set(qn('w:fldCharType'), 'end')

    run._r.append(b)
    run._r.append(i)
    run._r.append(e)


def force_update(doc):
    settings = doc.settings.element
    upd = OxmlElement('w:updateFields')
    upd.set(qn('w:val'), 'true')
    settings.append(upd)