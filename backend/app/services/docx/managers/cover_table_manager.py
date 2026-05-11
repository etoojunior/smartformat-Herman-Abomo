# cover_table_manager.py — font_size de la cover utilise comme base partout

from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


class CoverTableManager:

    BLEU_BORDURE = "1F4E79"
    BLEU_FOND    = "E8F0FE"
    GRIS_HEADER  = "D9D9D9"

    @staticmethod
    def remove_table_borders(table):
        tbl   = table._tbl
        tblPr = tbl.find(qn('w:tblPr'))
        if tblPr is None:
            tblPr = OxmlElement('w:tblPr')
            tbl.insert(0, tblPr)
        borders = OxmlElement('w:tblBorders')
        for name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            b = OxmlElement(f'w:{name}')
            b.set(qn('w:val'), 'none')
            borders.append(b)
        tblPr.append(borders)

    @staticmethod
    def set_cell_background(cell, color="D9D9D9"):
        tcPr = cell._tc.get_or_add_tcPr()
        shd  = OxmlElement('w:shd')
        shd.set(qn('w:fill'), color)
        shd.set(qn('w:val'),  'clear')
        tcPr.append(shd)

    @staticmethod
    def set_cell_border(cell, color="808080", size="8"):
        tc        = cell._tc
        tcPr      = tc.get_or_add_tcPr()
        tcBorders = OxmlElement('w:tcBorders')
        for side in ['top', 'left', 'bottom', 'right']:
            b = OxmlElement(f'w:{side}')
            b.set(qn('w:val'),   'single')
            b.set(qn('w:sz'),    size)
            b.set(qn('w:space'), '0')
            b.set(qn('w:color'), color)
            tcBorders.append(b)
        tcPr.append(tcBorders)

    @staticmethod
    def set_cell_padding(cell, padding=40):
        tc    = cell._tc
        tcPr  = tc.get_or_add_tcPr()
        tcMar = OxmlElement('w:tcMar')
        for side in ['top', 'left', 'bottom', 'right']:
            m = OxmlElement(f'w:{side}')
            m.set(qn('w:w'),    str(padding))
            m.set(qn('w:type'), 'dxa')
            tcMar.append(m)
        tcPr.append(tcMar)

    # ---------------------------------------------------------
    # THEME BOX — utilise font_size directement
    # ---------------------------------------------------------
    @staticmethod
    def create_theme_box(doc, text, font_size=14):
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        CoverTableManager.remove_table_borders(table)

        cell = table.cell(0, 0)
        CoverTableManager.set_cell_background(cell, CoverTableManager.BLEU_FOND)
        CoverTableManager.set_cell_border(cell, CoverTableManager.BLEU_BORDURE, "12")
        CoverTableManager.set_cell_padding(cell, 50)
        cell.width = Cm(15)

        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(0)
        p.paragraph_format.line_spacing = 1

        run = p.add_run(text.upper())
        run.font.name      = "Times New Roman"
        run.font.size      = Pt(font_size)
        run.font.bold      = True
        run.font.color.rgb = RGBColor(0, 0, 0)

        return table

    # ---------------------------------------------------------
    # MEMBRES TABLE — font_size de la cover = base
    # ---------------------------------------------------------
    @staticmethod
    def create_members_table(doc, membres, font_size=14):
        total = min(len(membres), 10)

        if total <= 3:
            reduction = 2
            padding   = 30
        elif total <= 6:
            reduction = 3
            padding   = 22
        elif total <= 8:
            reduction = 4
            padding   = 18
        else:
            reduction = 5
            padding   = 15

        header_fs = max(font_size - reduction,     8)
        cell_fs   = max(font_size - reduction - 1, 7)

        if total <= 3:
            col_widths = [Cm(7.5), Cm(4.5), Cm(4.0)]
        elif total <= 6:
            col_widths = [Cm(7.0), Cm(4.5), Cm(4.0)]
        elif total <= 8:
            col_widths = [Cm(7.0), Cm(4.2), Cm(3.8)]
        else:
            col_widths = [Cm(7.5), Cm(4.0), Cm(3.5)]

        headers = ["NOMS ET PRENOMS", "MATRICULE", "FILIERE"]

        table = doc.add_table(rows=total + 1, cols=3)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        CoverTableManager.remove_table_borders(table)

        for j, (header, width) in enumerate(zip(headers, col_widths)):
            cell = table.cell(0, j)
            cell.width = width
            CoverTableManager.set_cell_background(cell, CoverTableManager.GRIS_HEADER)
            CoverTableManager.set_cell_border(cell, "808080", "8")
            CoverTableManager.set_cell_padding(cell, 20)

            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after  = Pt(0)

            run = p.add_run(header)
            run.font.name = "Times New Roman"
            run.font.size = Pt(header_fs)
            run.font.bold = True

        for i, membre in enumerate(membres[:10], start=1):
            values = [
                membre.get("nom",       ""),
                membre.get("matricule", ""),
                membre.get("filiere",   "")
            ]
            for j, (value, width) in enumerate(zip(values, col_widths)):
                cell = table.cell(i, j)
                cell.width = width
                CoverTableManager.set_cell_border(cell, "A6A6A6", "6")
                CoverTableManager.set_cell_padding(cell, padding)

                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after  = Pt(0)

                run = p.add_run(str(value))
                run.font.name = "Times New Roman"
                run.font.size = Pt(cell_fs)

        return table


    # ---------------------------------------------------------
    # ANNEE ACADEMIQUE — footer section 0 (cover) sans encadrement
    # ---------------------------------------------------------
    @staticmethod
    def add_annee_academique(doc, annee, font_size=14):
        """
        Place l'annee academique dans le footer de la section 0.
        Toujours en bas de la cover, sans cadre.
        Le builder ecrasera ce footer sur les sections suivantes.
        """
        section = doc.sections[0]
        footer  = section.footer
        footer.is_linked_to_previous = False

        # Reutiliser le premier paragraphe — Word exige au moins 1
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()

        # Vider sans supprimer le paragraphe
        for r in list(p.runs):
            r._element.getparent().remove(r._element)

        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(0)

        run = p.add_run(f"Annee Academique : {annee}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(font_size)
        run.font.bold = True