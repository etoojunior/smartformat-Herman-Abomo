from docx.enum.section import WD_SECTION

from .managers.numbering_manager import paginate
from .templates.memoire.cover import add_cover
from .templates.memoire.template import add_main_content
from .managers.toc_manager import add_toc


class DocumentBuilder:

    def __init__(self, doc, data):
        self.doc = doc
        self.data = data

    def build(self):
        meta = self.data["meta"]
        content = self.data["sections_content"]

        # =========================
        # COVER
        # =========================
        add_cover(self.doc, meta)
        paginate(self.doc.sections[0], None, 1)

        # =========================
        # PRELIMINAIRES
        # =========================
        self.doc.add_section(WD_SECTION.NEW_PAGE)
        paginate(self.doc.sections[1], "roman", 1)

        for k in ["dedicace","remerciements","resume","abstract"]:
            self.doc.add_heading(k.upper(), level=1)
            p = self.doc.add_paragraph(content.get(k, ""))
            p.alignment = 3  # justify
            self.doc.add_page_break()

        # =========================
        # TOC
        # =========================
        self.doc.add_heading("TABLE DES MATIÈRES", level=1)
        add_toc(self.doc)

        # =========================
        # MAIN
        # =========================
        self.doc.add_page_break()
        self.doc.add_section(WD_SECTION.NEW_PAGE)
        paginate(self.doc.sections[2], "decimal", 1)

        add_main_content(self.doc, content)