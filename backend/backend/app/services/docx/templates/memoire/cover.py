from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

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