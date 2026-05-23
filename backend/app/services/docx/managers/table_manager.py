"""
Gestionnaire de tableaux : remplissage, adaptation taille, mode paysage.
"""

import re
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT


class TableManager:

    DEFAULT_FONT_SIZE = 12
    MIN_FONT_SIZE = 9
    LANDSCAPE_THRESHOLD = 5

    def __init__(self):
        pass

    def needs_landscape(self, text):
        """Vérifie si le tableau nécessite un paysage (>5 colonnes)."""
        data = self._parse_data(text)

        if not data:
            return False

        cols = max(len(row) for row in data)

        return cols > self.LANDSCAPE_THRESHOLD

    def create_table(self, doc, text):
        """Crée un tableau rempli."""

        data = self._parse_data(text)

        # Fallback tableau vide sécurisé
        if not data:
            table = doc.add_table(rows=3, cols=3)
            table.style = "Table Grid"
            return table

        rows = len(data)
        cols = max(len(row) for row in data)

        table = doc.add_table(rows=rows, cols=cols)
        table.style = "Table Grid"

        font_size = (
            self.MIN_FONT_SIZE
            if cols > self.LANDSCAPE_THRESHOLD
            else self.DEFAULT_FONT_SIZE
        )

        self._fill_table(table, data, font_size)

        return table

    def create_landscape_section(self, doc):
        """Crée une section paysage."""
        section = doc.add_section(1)

        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Cm(29.7)
        section.page_height = Cm(21.0)

        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

        return section

    def create_portrait_section(self, doc):
        """Retour au mode portrait."""
        section = doc.add_section(1)

        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)

        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

        return section

    def _fill_table(self, table, data, font_size):
        """Remplit les cellules."""

        for i, row in enumerate(data):

            for j, cell_text in enumerate(row):

                if j >= len(table.rows[i].cells):
                    continue

                cell = table.rows[i].cells[j]

                # Sécurité si valeur non string
                cell.text = str(cell_text).strip()

                for paragraph in cell.paragraphs:

                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

                    for run in paragraph.runs:
                        run.font.name = "Times New Roman"
                        run.font.size = Pt(font_size)
                        run.font.color.rgb = RGBColor(0, 0, 0)

    def _parse_data(self, text):
        """Extrait les données après data=."""

        if not text:
            return None

        match = re.search(r"data=(.+)", text, re.DOTALL)

        if not match:
            return None

        raw = match.group(1).strip()

        if not raw:
            return None

        lines = raw.split("\n")

        data = []

        for line in lines:

            line = line.strip()

            if (
                not line
                or line.startswith("caption=")
                or line.startswith("source=")
            ):
                continue

            # Format pipe prioritaire
            if "|" in line:
                row = [c.strip() for c in line.split("|")]

            # Fallback CSV
            else:
                row = [c.strip() for c in line.split(",")]

            # Ignore lignes totalement vides
            if any(cell for cell in row):
                data.append(row)

        return data if data else None