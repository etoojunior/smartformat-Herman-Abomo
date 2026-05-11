from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path


def _remove_cell_borders(cell):

    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()

    tcBorders = OxmlElement('w:tcBorders')

    for b in ['top', 'left', 'bottom', 'right']:
        border = OxmlElement(f'w:{b}')
        border.set(qn('w:val'), 'none')
        tcBorders.append(border)

    tcPr.append(tcBorders)


def _set_table_borders_none(table):

    tbl = table._tbl

    tblPr = tbl.find(qn('w:tblPr'))

    if tblPr is None:
        tblPr = OxmlElement('w:tblPr')
        tbl.insert(0, tblPr)

    tblBorders = OxmlElement('w:tblBorders')

    for border_name in [
        'top',
        'left',
        'bottom',
        'right',
        'insideH',
        'insideV'
    ]:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'none')
        tblBorders.append(border)

    tblPr.append(tblBorders)


def _get_logo_dir():

    app_dir = Path(__file__).resolve()

    while app_dir.name != "app" and app_dir.parent != app_dir:
        app_dir = app_dir.parent

    return app_dir / "assets"


def _write_lines(cell, lines):

    existing = list(cell.paragraphs)

    first_used = False

    for text in lines:

        if not first_used and existing:

            p = existing[0]

            for r in list(p.runs):
                r._element.getparent().remove(r._element)

            first_used = True

        else:
            p = cell.add_paragraph()

        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)

        run = p.add_run(text)

        run.font.name = "Times New Roman"
        run.font.size = Pt(7.5)
        run.font.bold = True


def add_university_header(doc, meta=None):

    meta = meta or {}

    header_style = meta.get("header_style", "standard")

    universite = meta.get(
        "universite",
        "UNIVERSITÉ D'EBOLOWA"
    )

    faculte = meta.get(
        "faculte",
        "FACULTÉ DES SCIENCES"
    )

    bp = meta.get(
        "bp",
        "B.P. .......... EBOLOWA"
    )

    tel = meta.get(
        "tel",
        "TÉL. (237) 699730781"
    )

    faculte_en = faculte.replace(
        "FACULTÉ DES SCIENCES",
        "FACULTY OF SCIENCE"
    ).replace(
        "Faculté des Sciences",
        "Faculty of Science"
    )

    # =========================
    # TABLE HEADER
    # =========================

    table = doc.add_table(rows=1, cols=3)

    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    _set_table_borders_none(table)

    widths = [Cm(7), Cm(3), Cm(7)]

    for i, cell in enumerate(table.rows[0].cells):

        cell.width = widths[i]

        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()

        tcW = OxmlElement('w:tcW')
        tcW.set(qn('w:w'), str(int(widths[i].cm * 567)))
        tcW.set(qn('w:type'), 'dxa')

        tcPr.append(tcW)

        _remove_cell_borders(cell)

    left_cell = table.rows[0].cells[0]
    mid_cell = table.rows[0].cells[1]
    right_cell = table.rows[0].cells[2]

    # =========================
    # CONTENT
    # =========================

    if header_style == "memoire":

        left_lines = [
            universite.upper(),
            "*******",
            faculte.upper(),
            "*******",
            "UNITÉ DE FORMATION",
            "DOCTORALE EN SCIENCES",
            "APPLIQUÉES ET TECHNOLOGIES",
            "INDUSTRIELLES",
        ]

        right_lines = [
            "THE " + universite.replace(
                "UNIVERSITÉ D'EBOLOWA",
                "UNIVERSITY OF EBOLOWA"
            ).upper(),
            "*******",
            faculte_en.upper(),
            "*******",
            "DOCTORAL TRAINING UNIT",
            "IN APPLIED SCIENCES",
            "AND INDUSTRIAL",
            "TECHNOLOGIES",
        ]

    else:

        left_lines = [
            "RÉPUBLIQUE DU CAMEROUN",
            "PAIX - TRAVAIL - PATRIE",
            "*******",
            "MINISTÈRE DE",
            "L'ENSEIGNEMENT SUPÉRIEUR",
            "*******",
            universite.upper(),
            "*******",
            faculte.upper(),
            "*******",
            bp.upper(),
            tel.upper(),
        ]

        right_lines = [
            "REPUBLIC OF CAMEROON",
            "PEACE - WORK - FATHERLAND",
            "*******",
            "MINISTRY OF",
            "HIGHER EDUCATION",
            "*******",
            ("THE " + universite).upper(),
            "*******",
            faculte_en.upper(),
            "*******",
            bp.replace("B.P.", "P.O. BOX").upper(),
            tel.upper(),
        ]

    _write_lines(left_cell, left_lines)
    _write_lines(right_cell, right_lines)

    # =========================
    # LOGOS
    # =========================

    logo_dir = _get_logo_dir()

    logo_top = logo_dir / "fac_logo_dessus.png"
    logo_bottom = logo_dir / "fac_logo_dessous.png"

    LOGO_W = Inches(0.72)

    if logo_top.exists():

        p_top = mid_cell.paragraphs[0]

        p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p_top.paragraph_format.space_before = Pt(0)
        p_top.paragraph_format.space_after = Pt(1)

        run_top = p_top.add_run()

        run_top.add_picture(
            str(logo_top),
            width=LOGO_W
        )

    if logo_bottom.exists():

        p_bottom = mid_cell.add_paragraph()

        p_bottom.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p_bottom.paragraph_format.space_before = Pt(1)
        p_bottom.paragraph_format.space_after = Pt(0)

        run_bottom = p_bottom.add_run()

        run_bottom.add_picture(
            str(logo_bottom),
            width=LOGO_W
        )

    # =========================
    # ESPACE APRÈS HEADER
    # =========================

    p = doc.add_paragraph()

    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)