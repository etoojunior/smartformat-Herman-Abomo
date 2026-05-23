from importlib import import_module

from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from app.chartes.structure import STRUCTURE

from .managers.border_manager import (
    add_page_border,
    remove_borders_from_last_section,
)
from .managers.numbering_manager import paginate
from .managers.section_manager import add_heading, add_para
from .managers.style_manager import set_style
from .managers.toc_manager import add_toc, force_update


# =========================================================
# MARGINS
# =========================================================

def _apply_margins(section):
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)


def _apply_cover_margins(section):
    section.top_margin = Cm(1.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(0.3)
    section.right_margin = Cm(0.5)


# =========================================================
# TEMPLATE LOADER
# =========================================================

def _load_template(document_type):

    base = f"app.services.docx.templates.{document_type}"

    cover_module = import_module(f"{base}.cover")
    template_module = import_module(f"{base}.template")

    return (
        cover_module.add_cover,
        template_module.add_main_content,
    )


# =========================================================
# FIX TOC STYLES
# =========================================================

def _fix_illustration_styles(doc):

    for style_name in [
        "TOC1",
        "TOC2",
        "TOC3",
        "Table of Figures",
    ]:

        try:
            style = doc.styles[style_name]
            style.font.bold = False
            style.font.italic = False

        except KeyError:
            continue


# =========================================================
# LIST OF FIGURES
# =========================================================

def _add_list_of_figures(doc):

    p = doc.add_paragraph()
    run = p.add_run()

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\h \\z \\c "Figure" '
    run._r.append(instr)

    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run._r.append(fld_sep)

    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_end)


# =========================================================
# LIST OF TABLES
# =========================================================

def _add_list_of_tables(doc):

    p = doc.add_paragraph()
    run = p.add_run()

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\h \\z \\c "Tableau" '
    run._r.append(instr)

    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run._r.append(fld_sep)

    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_end)


# =========================================================
# CLEAN FOOTER
# =========================================================

def _clean_footer(section):

    footer = section.footer
    footer.is_linked_to_previous = False

    for p in footer.paragraphs:
        p.clear()


# =========================================================
# ORDER BODY KEYS
# =========================================================

def _ordered_body_keys(doc_type, structure, content):

    pre = set(structure.get("pre", []))
    post = set(structure.get("post", []))

    allowed = {
        k for k in content
        if k not in pre and k not in post
    }

    ordered = []
    seen = set()

    def add_key(key):

        if key in allowed and key not in seen:
            ordered.append(key)
            seen.add(key)

    intro = structure.get("intro")

    if intro:
        add_key(intro)

    if doc_type == "expose":
        add_key("developpement")

    for key in structure.get("chapters", []):
        add_key(key)

    conclusion = structure.get("conclusion")

    if conclusion:
        add_key(conclusion)

    for key in structure.get("body", []):
        add_key(key)

    # Compatibilité fallback
    for key in content:

        if key in allowed and key not in seen:
            ordered.append(key)
            seen.add(key)

    return ordered


# =========================================================
# DOCUMENT BUILDER
# =========================================================

class DocumentBuilder:

    def __init__(self, doc, data):

        self.doc = doc
        self.data = data

    # =====================================================
    # BUILD
    # =====================================================

    def build(self):

        doc_type = self.data["document_type"]

        meta = self.data.get("meta", {})
        content = self.data.get("sections_content", {})

        structure = STRUCTURE.get(doc_type)

        if not structure:
            raise ValueError(
                f"Unsupported document type: {doc_type}"
            )

        # Global style
        set_style(self.doc)

        # Load template
        add_cover, add_main_content = _load_template(doc_type)

        # Cover
        cover_section = self.doc.sections[0]

        _apply_cover_margins(cover_section)

        add_cover(self.doc, meta)

        # Special case demande
        if doc_type == "demande":

            _apply_margins(cover_section)

            add_main_content(
                self.doc,
                content,
                meta,
            )

            force_update(self.doc)

            return

        # Border only on cover
        add_page_border(self.doc)

        # Roman pagination section
        self.doc.add_section(WD_SECTION.NEW_PAGE)

        remove_borders_from_last_section(self.doc)

        roman_section = self.doc.sections[-1]

        _clean_footer(roman_section)

        _apply_margins(roman_section)

        paginate(
            roman_section,
            "roman",
            1,
        )

        # =================================================
        # PRE SECTIONS
        # =================================================

        for section in structure.get("pre", []):

            if section == "page_garde":
                continue

            # TOC
            if section in (
                "table_matieres",
                "sommaire",
            ):

                title = (
                    "SOMMAIRE"
                    if section == "sommaire"
                    else "TABLE DES MATIÈRES"
                )

                add_heading(
                    self.doc,
                    title,
                    level=1,
                )

                add_toc(self.doc)

                self.doc.add_page_break()

                continue

            # List figures
            if section == "liste_figures":

                add_heading(
                    self.doc,
                    "LISTE DES FIGURES",
                    level=1,
                )

                _add_list_of_figures(self.doc)

                self.doc.add_page_break()

                continue

            # List tables
            if section == "liste_tableaux":

                add_heading(
                    self.doc,
                    "LISTE DES TABLEAUX",
                    level=1,
                )

                _add_list_of_tables(self.doc)

                self.doc.add_page_break()

                continue

            # Normal pre section
            text = str(
                content.get(section, "") or ""
            )

            add_heading(
                self.doc,
                section.replace("_", " ").upper(),
                level=1,
            )

            add_para(
                self.doc,
                text,
            )

            self.doc.add_page_break()

        # =================================================
        # ARABIC SECTION
        # =================================================

        self.doc.add_section(WD_SECTION.NEW_PAGE)

        remove_borders_from_last_section(self.doc)

        arabic_section = self.doc.sections[-1]

        _clean_footer(arabic_section)

        _apply_margins(arabic_section)

        paginate(
            arabic_section,
            "arabic",
            1,
        )

        # =================================================
        # MAIN CONTENT
        # =================================================

        all_body_keys = _ordered_body_keys(
            doc_type,
            structure,
            content,
        )

        body_content = {
            k: content.get(k, "")
            for k in all_body_keys
        }

        add_main_content(
            self.doc,
            body_content,
            ordered_keys=all_body_keys,
        )

        # =================================================
        # POST SECTIONS
        # =================================================

        for section in structure.get("post", []):

            text = str(
                content.get(section, "") or ""
            )

            if not text.strip():
                continue

            self.doc.add_page_break()

            # Annexes
            if section == "annexes":

                annex_content = {
                    "annexes": text
                }

                add_main_content(
                    self.doc,
                    annex_content,
                    ordered_keys=["annexes"],
                )

            # References
            elif section == "references_bibliographiques":

                add_heading(
                    self.doc,
                    section.replace("_", " ").upper(),
                    level=1,
                )

                references = [
                    ref.strip()
                    for ref in text.split("\n")
                    if ref.strip()
                ]

                for ref in references:

                    p = self.doc.add_paragraph(
                        style="List Number"
                    )

                    run = p.add_run(ref)

                    run.font.name = "Times New Roman"
                    run.font.size = Pt(12)

            # Normal post section
            else:

                add_heading(
                    self.doc,
                    section.replace("_", " ").upper(),
                    level=1,
                )

                add_para(
                    self.doc,
                    text,
                )

        # Final update
        force_update(self.doc)

        _fix_illustration_styles(self.doc)