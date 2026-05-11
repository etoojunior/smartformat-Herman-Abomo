from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

def to_roman(num):
    romans = [(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    result = ""
    for v,s in romans:
        while num >= v:
            result += s
            num -= v
    return result


def paginate(section, fmt, start):
    sectPr = section._sectPr

    footer = section.footer
    footer.is_linked_to_previous = False

    # clean footer
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)

    if fmt is None:
        return

    pg = OxmlElement('w:pgNumType')

    if fmt == "roman":
        pg.set(qn('w:fmt'), 'lowerRoman')
    else:
        pg.set(qn('w:fmt'), 'decimal')

    pg.set(qn('w:start'), str(start))
    sectPr.append(pg)

    p = footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    run = p.add_run()

    b = OxmlElement('w:fldChar')
    b.set(qn('w:fldCharType'), 'begin')

    i = OxmlElement('w:instrText')
    i.set(qn('xml:space'), 'preserve')
    i.text = " PAGE "

    e = OxmlElement('w:fldChar')
    e.set(qn('w:fldCharType'), 'end')

    run._r.append(b)
    run._r.append(i)
    run._r.append(e)