"""
Gestionnaire de contenu avancé : figures, tableaux, images.
"""

import json
import re
from pathlib import Path

from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from .content_analyzer import ContentAnalyzer
from .table_manager import TableManager
from .image_manager import ImageManager


# =========================
# CONFIG
# =========================

_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent
    / "chartes"
    / "advanced_formatting.json"
)

try:
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        CONFIG = json.load(f)
except Exception:
    CONFIG = {}


# =========================
# CONTENT MANAGER
# =========================

class ContentManager:

    def __init__(self):
        self.last_heading = None
        self.analyzer = ContentAnalyzer()
        self._seq_counters = {}

        self.table_manager = TableManager()
        self.image_manager = ImageManager()

    # =====================
    # HEADINGS
    # =====================

    def set_last_heading(self, text):

        if not text:
            return

        clean = re.sub(
            r'^CHAPITRE\s+[IVXivx]+\s*:\s*',
            '',
            str(text),
            flags=re.IGNORECASE
        )

        clean = re.sub(
            r'^[\dIVXivx]+(\.\d+)*\.?\s*',
            '',
            clean
        )

        self.last_heading = clean.strip()

    # =====================
    # CONTENT ROUTER
    # =====================

    def add_content(self, doc, text):

        if not isinstance(text, str):
            return

        text = text.strip()

        if not text:
            return

        # évite captions seules injectées comme paragraphes
        if text.startswith("caption="):
            return

        # CORRECTION : [TABLEAU] alias → normaliser vers [TABLE]
        if "[TABLEAU]" in text:
            text = text.replace("[TABLEAU]", "[TABLE]", 1)

        if "[FIGURE]" in text:
            self._add_figure(doc, text)

        elif "[TABLE]" in text:
            self._add_table(doc, text)

        elif "[IMAGE]" in text:
            self._add_image(doc, text)

        else:
            from .style_manager import add_para
            add_para(doc, text)

    # =====================
    # LANDSCAPE
    # =====================

    def needs_landscape(self, text):

        if not isinstance(text, str):
            return False

        # CORRECTION : [TABLEAU] est alias de [TABLE]
        normalized = text.replace("[TABLEAU]", "[TABLE]")
        if "[TABLE]" in normalized:
            return self.table_manager.needs_landscape(normalized)

        return False

    def get_table_manager(self):
        return self.table_manager

    # =====================
    # IMAGE GALLERY
    # =====================

    def add_image_gallery(self, doc, images_block, annex_title=""):
        """
        Galerie d'images = 1 seule figure globale.
        """

        if not images_block:
            return

        images = []
        captions = []

        for block in images_block:

            src = self._parse_meta(block, "src")
            caption = self._parse_meta(block, "caption")

            images.append({
                "src": src,
                "caption": caption
            })

            if caption:
                captions.append(caption.strip())

        inserted = False

        for img in images:

            if not img["src"]:
                continue

            try:
                self.image_manager.insert_image(doc, img["src"])
                inserted = True
            except Exception as e:
                print(f"⚠️ Erreur insertion image galerie: {e}")

        if not inserted:
            return

        final_caption = ""

        if annex_title:

            cleaned_title = re.sub(
                r'^ANNEXE(S)?\s+[0-9IVXivx]+\s*:\s*',
                '',
                annex_title,
                flags=re.IGNORECASE
            ).strip()

            cleaned_title = re.sub(
                r'^ANNEXE(S)?\s*:\s*',
                '',
                cleaned_title,
                flags=re.IGNORECASE
            ).strip()

            if cleaned_title:
                final_caption = cleaned_title

        elif captions:
            final_caption = captions[0]

        elif self.last_heading:
            final_caption = self.last_heading

        final_caption = final_caption.strip()

        if final_caption:
            self._add_figure_caption_paragraph(doc, final_caption)

    # =====================
    # CAPTION HELPERS
    # =====================

    def _format_caption(self, text):

        if not text:
            return ""

        text = str(text).strip().lower()

        if ": " in text:
            prefix, rest = text.split(": ", 1)

            rest = rest.strip()

            if rest:
                rest = rest[0].upper() + rest[1:]

            return f"{prefix}: {rest}"

        if text:
            text = text[0].upper() + text[1:]

        return text

    def _add_seq_field(self, paragraph, seq_type):

        self._seq_counters[seq_type] = (
            self._seq_counters.get(seq_type, 0) + 1
        )

        current_num = str(self._seq_counters[seq_type])

        run = paragraph.add_run()

        fldChar_begin = OxmlElement('w:fldChar')
        fldChar_begin.set(qn('w:fldCharType'), 'begin')
        run._r.append(fldChar_begin)

        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = f' SEQ {seq_type} \\* ARABIC '
        run._r.append(instrText)

        fldChar_separate = OxmlElement('w:fldChar')
        fldChar_separate.set(qn('w:fldCharType'), 'separate')
        run._r.append(fldChar_separate)

        t = OxmlElement('w:t')
        t.text = current_num
        run._r.append(t)

        fldChar_end = OxmlElement('w:fldChar')
        fldChar_end.set(qn('w:fldCharType'), 'end')
        run._r.append(fldChar_end)

    def _apply_caption_style(
        self,
        doc,
        paragraph,
        bold,
        italic,
        alignment,
        color=RGBColor(0, 0, 0)
    ):

        try:
            paragraph.style = doc.styles["Caption"]
        except KeyError:
            pass

        paragraph.alignment = alignment

        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.font.bold = bold
            run.font.italic = italic
            run.font.color.rgb = color

    # =====================
    # FIGURE CAPTION
    # =====================

    def _add_figure_caption_paragraph(self, doc, desc):

        p = doc.add_paragraph()

        run = p.add_run("Figure ")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.italic = True
        run.font.bold = True

        self._add_seq_field(p, "Figure")

        desc = self._format_caption(desc)

        run = p.add_run(f" : {desc}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.italic = True
        run.font.bold = True

        self._apply_caption_style(
            doc,
            p,
            bold=True,
            italic=True,
            alignment=WD_ALIGN_PARAGRAPH.CENTER
        )

        return p

    # =====================
    # TABLE CAPTION
    # =====================

    def _add_table_caption_paragraph(self, doc, desc):

        p = doc.add_paragraph()

        run = p.add_run("Tableau ")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.bold = True

        self._add_seq_field(p, "Tableau")

        desc = self._format_caption(desc)

        run = p.add_run(f" : {desc}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.bold = True

        self._apply_caption_style(
            doc,
            p,
            bold=True,
            italic=False,
            alignment=WD_ALIGN_PARAGRAPH.LEFT
        )

        return p

    # =====================
    # META PARSER
    # =====================

    def _parse_meta(self, text, key):

        if not isinstance(text, str):
            return ""

        match = re.search(
            rf"{re.escape(key)}=(.+)",
            text
        )

        if not match:
            return ""

        return match.group(1).strip()

    # =====================
    # FIGURE
    # =====================

    def _add_figure(self, doc, text):

        caption = self._parse_meta(text, "caption")

        if not caption and self.last_heading:
            caption = self.last_heading

        p = doc.add_paragraph("[Insérer la figure ici]")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        self._add_figure_caption_paragraph(doc, caption)

    # =====================
    # TABLE
    # =====================

    def _add_table(self, doc, text):

        caption = self._parse_meta(text, "caption")

        if not caption and self.last_heading:
            caption = self.last_heading

        caption_para = self._add_table_caption_paragraph(
            doc,
            caption
        )

        caption_para.paragraph_format.keep_with_next = True

        try:
            self.table_manager.create_table(doc, text)
        except Exception as e:
            print(f"⚠️ Erreur création tableau: {e}")
            doc.add_paragraph("[Erreur génération tableau]")

        source = self._parse_meta(text, "source")

        if source:

            p = doc.add_paragraph(f"Source : {source}")

            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(18)

            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(12)
                run.font.italic = True

    # =====================
    # IMAGE
    # =====================

    def _add_image(self, doc, text):

        src = self._parse_meta(text, "src")

        if not src:
            return

        try:
            self.image_manager.insert_image(doc, src)
        except Exception as e:
            print(f"⚠️ Erreur insertion image: {e}")
            doc.add_paragraph("[Image introuvable]")