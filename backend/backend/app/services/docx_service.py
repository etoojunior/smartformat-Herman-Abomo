import re
import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION

# ===== OPTION WORD AUTO UPDATE =====
try:
    import win32com.client
    WORD_AVAILABLE = True
except:
    WORD_AVAILABLE = False

# =========================
# HELPERS
# =========================

def to_roman(num):
    romans = [(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    result = ""
    for v,s in romans:
        while num >= v:
            result += s
            num -= v
    return result

# =========================
# STYLE
# =========================

def set_style(doc):
    style = doc.styles['Normal']
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

# =========================
# COVER
# =========================

def add_cover(doc, meta):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    elements = [
        meta.get("universite",""),
        meta.get("faculte",""),
        meta.get("departement",""),
        meta.get("specialite",""),
        "",
        meta.get("type_document","").upper(),
        "",
        "Thème : " + meta.get("theme",""),
        "",
        "Présenté par : " + meta.get("etudiant",""),
        "Encadré par : " + meta.get("encadreur",""),
        "",
        meta.get("annee_academique","")
    ]

    for el in elements:
        run = p.add_run(el + "\n")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)

    doc.add_page_break()

# =========================
# HEADINGS
# =========================

def add_heading(doc, text, level):
    h = doc.add_heading(text, level=level)

    for r in h.runs:
        r.font.name = "Times New Roman"
        r.font.color.rgb = RGBColor(0,0,0)

    if level == 1:
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in h.runs:
            r.font.size = Pt(14)
            r.bold = True
    else:
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT

# =========================
# BODY
# =========================

def add_para(doc, text):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5

# =========================
# PAGINATION
# =========================

def paginate(section, fmt, start):
    sectPr = section._sectPr

    footer = section.footer
    footer.is_linked_to_previous = False

    # 🔥 CLEAN FOOTER (IMPORTANT)
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)

    # 🔥 CAS COVER → PAS DE NUMÉRO
    if fmt is None:
        return

    # ===== FORMAT NUMÉRO =====
    pg = OxmlElement('w:pgNumType')

    if fmt == "roman":
        pg.set(qn('w:fmt'), 'lowerRoman')
    else:
        pg.set(qn('w:fmt'), 'decimal')

    pg.set(qn('w:start'), str(start))
    sectPr.append(pg)

    # ===== AJOUT NUMÉRO =====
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

# =========================
# TOC
# =========================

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

# =========================
# WORD UPDATE
# =========================

def update_word(path):
    if not WORD_AVAILABLE:
        return

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False

    doc = word.Documents.Open(os.path.abspath(path))
    doc.Fields.Update()

    for t in doc.TablesOfContents:
        t.Update()

    doc.Save()
    doc.Close()
    word.Quit()

# =========================
# MAIN
# =========================

def generate_docx(data, path="output.docx"):

    doc = Document()
    set_style(doc)

    meta = data["meta"]
    content = data["sections_content"]

    # COVER
    add_cover(doc, meta)
    paginate(doc.sections[0], None, 1)

    # PRE
    doc.add_section(WD_SECTION.NEW_PAGE)
    paginate(doc.sections[1], "roman", 1)

    for k in ["dedicace","remerciements","resume","abstract"]:
        add_heading(doc, k.upper(), 1)
        add_para(doc, content.get(k,""))
        doc.add_page_break()

    # TOC
    add_heading(doc, "TABLE DES MATIÈRES", 1)
    add_toc(doc)

    # MAIN
    doc.add_page_break()
    doc.add_section(WD_SECTION.NEW_PAGE)
    paginate(doc.sections[2], "decimal", 1)

    chapters = [
        "introduction_generale",
        "revue_litterature",
        "materiel_methodes",
        "resultats_discussion",
        "conclusion_generale"
    ]

    i = 1
    for ch in chapters:

        add_heading(doc, f"CHAPITRE {to_roman(i)} : {ch.replace('_',' ').upper()}", 1)

        txt = content.get(ch,"")

        for line in txt.split("\n"):
            line = line.strip()

            if not line:
                continue

            if re.match(r"^\d+\.\d+\.\d+", line):
                add_heading(doc, line, 3)
            elif re.match(r"^\d+\.\d+", line):
                add_heading(doc, line, 2)
            else:
                add_para(doc, line)

        i += 1
        doc.add_page_break()

    # FINAL
    force_update(doc)
    doc.save(path)
    update_word(path)

    return path