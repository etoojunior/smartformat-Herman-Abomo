"""
native_preserve_formatter.py — SmartFormat academic DOCX preservation engine.

Goal
----
For academic documents that already come from a DOCX source, the source DOCX is the
truth. The engine must not rebuild complex content from plain text. It preserves the
native Word package, then performs safe academic cleanups only where we can do so
without breaking tables, figures, charts, diagrams, section orientations, or embedded
objects.

Applied to: memoire, rapport_stage, rapport_projet, expose.
Demande remains handled by the simple template engine.
"""

from __future__ import annotations

import copy
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Literal, Optional

from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

ACADEMIC_NATIVE_TYPES = {"memoire", "rapport_stage", "rapport_projet", "expose"}
ILLUSTRATION_LIST_TYPES = {"memoire", "rapport_stage", "rapport_projet"}

CAPTION_KIND_TABLE = "table"
CAPTION_KIND_FIGURE = "figure"
CAPTION_KIND_PHOTO = "photo"
CAPTION_KIND_SOURCE = "source"

NAV_TOC = "toc"
NAV_FIGURES = "figures"
NAV_TABLES = "tables"
NAV_IMAGES = "images"
NAV_ABBREVIATIONS = "abreviations"

# Prefixes that can denote a visual caption. Graphiques, schémas and captures are
# intentionally normalized into Figure entries in long academic documents.
FIGURE_LABEL_RE = r"(?:figure|fig\.?|sch[ée]ma|schema|graphique|diagramme|capture|illustration|image)"
TABLE_LABEL_RE = r"(?:tableau|table)"
PHOTO_LABEL_RE = r"(?:photo)"

CAPTION_RE = re.compile(
    # A caption must have either an explicit number or an explicit separator
    # after the label. This prevents false positives such as "Table des matières"
    # or "Diagrammes de classes".
    rf"^\s*(?:[•\-–—▪▸◆→✓✔☐○‣⁃]\s*)?"
    rf"(?P<label>{TABLE_LABEL_RE}|{FIGURE_LABEL_RE}|{PHOTO_LABEL_RE})"
    rf"(?:\s+(?P<num>[0-9]+|[IVXLCDM]+))?"
    rf"\s*(?P<sep>[:.\-–—])\s*(?P<title>\S.*)?$",
    re.I,
)

SOURCE_RE = re.compile(r"^\s*(source|sources|ce)\s*[:：]\s*\S", re.I)

BODY_START_RE = re.compile(
    r"^(resume|résumé|abstract|introduction|introduction generale|introduction générale|"
    r"chapitre\b|partie\b|premiere partie|première partie|i\s*[-.)]?\s+|i\.|1\s*[.)-])",
    re.I,
)

NAV_HEADING_PATTERNS = {
    NAV_TOC: re.compile(r"^(table des matieres|table des matières|sommaire)$", re.I),
    NAV_FIGURES: re.compile(r"^(liste des figures|liste des schemas|liste des schémas|table des figures)$", re.I),
    NAV_TABLES: re.compile(r"^(liste des tableaux|table des tableaux)$", re.I),
    NAV_IMAGES: re.compile(r"^(liste des images|liste des illustrations|table des illustrations)$", re.I),
    NAV_ABBREVIATIONS: re.compile(r"^(liste des abreviations|liste des abréviations|table d'abreviations|table d’abréviations)$", re.I),
}

EXCLUDE_HEADING_RE = re.compile(
    r"^(table des matieres|table des matières|sommaire|liste des figures|liste des tableaux|"
    r"liste des images|liste des illustrations|liste des abreviations|liste des abréviations|"
    r"source\s*:|sources\s*:|tableau\s*\d*\s*[:.\-–—]|figure\s*\d*\s*[:.\-–—]|"
    r"fig\.\s*\d*\s*[:.\-–—]|photo\s*\d*\s*[:.\-–—])",
    re.I,
)

ANNEX_RE = re.compile(r"^annex(?:e|es)\b", re.I)


@dataclass
class Block:
    index: int
    element: object
    kind: Literal["paragraph", "table"]
    text: str = ""
    nav_kind: Optional[str] = None
    in_navigation: bool = False
    in_annexes: bool = False
    is_visual: bool = False
    is_caption: bool = False
    caption_kind: Optional[str] = None
    caption_label: str = ""
    caption_old_num: Optional[str] = None
    caption_title: str = ""
    is_source: bool = False
    is_heading: bool = False
    heading_level: int = 0


@dataclass
class RegistryEntry:
    kind: Literal["table", "figure", "photo"]
    number: int
    title: str
    caption_block: Optional[int]
    object_block: Optional[int]
    old_num: Optional[str] = None
    old_label: str = ""
    section: Literal["body", "annexes"] = "body"

    @property
    def list_label(self) -> str:
        if self.kind == "table":
            return f"Tableau {self.number} : {self.title}".strip()
        if self.kind == "photo":
            return f"Photo {self.number} : {self.title}".strip()
        return f"Figure {self.number} : {self.title}".strip()


# ---------------------------------------------------------------------------
# Small XML/document helpers
# ---------------------------------------------------------------------------

def _strip_accents(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in value if not unicodedata.combining(ch))


def _norm(value: str) -> str:
    value = _strip_accents(str(value or "")).lower()
    value = value.replace("\u00a0", " ")
    value = re.sub(r"[\u200b\u200c\u200d\u200e\u200f\ufeff]", "", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip(" \t\r\n:.-–—")


def _clean_visible_text(value: str) -> str:
    value = str(value or "")
    value = value.replace("**", "")
    value = re.sub(r"^\s*\[H[123]\]\s*", "", value)
    value = re.sub(r"^\s*\[SECTION_TITLE\]\s*", "", value)
    value = re.sub(r"[\u200b\u200c\u200d\u200e\u200f\ufeff]", "", value)
    value = value.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", value).strip()


def _iter_body_blocks(doc: DocxDocument) -> list[tuple[str, object]]:
    body = doc.element.body
    blocks = []
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            blocks.append(("paragraph", child))
        elif child.tag == qn("w:tbl"):
            blocks.append(("table", child))
        # w:sectPr is intentionally ignored as a content block, but preserved.
    return blocks


def _paragraph_text_from_element(element) -> str:
    texts = []
    for node in element.iter(qn("w:t")):
        texts.append(node.text or "")
    return "".join(texts)


def _set_paragraph_text_from_element(element, text: str) -> None:
    # Safe only for pure text paragraphs (captions/list entries/headings). It is
    # never called on visual paragraphs to avoid deleting drawings.
    for r in list(element.findall(qn("w:r"))):
        element.remove(r)
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    element.append(run)


def _paragraph_has_visual(element) -> bool:
    # Images, charts, diagrams, shapes, OLE/VML and embedded objects all live in
    # drawing/pict/object-ish nodes. We do not need to fully understand them here;
    # preserving the source package keeps the visual relations intact.
    visual_tags = {
        qn("w:drawing"),
        qn("w:pict"),
        qn("w:object"),
    }
    for child in element.iter():
        if child.tag in visual_tags:
            return True
        # Office chart/diagram tags are usually below w:drawing. Keep a broader
        # fallback for charts if namespaces differ.
        if isinstance(child.tag, str) and (child.tag.endswith("}chart") or child.tag.endswith("}graphic")):
            return True
    return False


def _element_parent(element):
    return element.getparent()


def _remove_element(element) -> None:
    parent = _element_parent(element)
    if parent is not None:
        parent.remove(element)


def _insert_paragraph_after_element(element, text: str):
    new_p = OxmlElement("w:p")
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    new_p.append(run)
    element.addnext(new_p)
    return new_p


def _apply_run_font_to_element(element, size=12, bold=None, italic=None):
    for r in element.iter(qn("w:r")):
        r_pr = r.find(qn("w:rPr"))
        if r_pr is None:
            r_pr = OxmlElement("w:rPr")
            r.insert(0, r_pr)

        r_fonts = r_pr.find(qn("w:rFonts"))
        if r_fonts is None:
            r_fonts = OxmlElement("w:rFonts")
            r_pr.append(r_fonts)
        r_fonts.set(qn("w:ascii"), "Times New Roman")
        r_fonts.set(qn("w:hAnsi"), "Times New Roman")
        r_fonts.set(qn("w:cs"), "Times New Roman")

        sz = r_pr.find(qn("w:sz"))
        if sz is None:
            sz = OxmlElement("w:sz")
            r_pr.append(sz)
        sz.set(qn("w:val"), str(int(size * 2)))

        if bold is not None:
            b = r_pr.find(qn("w:b"))
            if bold and b is None:
                r_pr.append(OxmlElement("w:b"))
            elif not bold and b is not None:
                r_pr.remove(b)

        if italic is not None:
            i = r_pr.find(qn("w:i"))
            if italic and i is None:
                r_pr.append(OxmlElement("w:i"))
            elif not italic and i is not None:
                r_pr.remove(i)


def _set_paragraph_alignment(element, align: Optional[str]) -> None:
    if align not in {"center", "left", "right", "both"}:
        return
    p_pr = element.find(qn("w:pPr"))
    if p_pr is None:
        p_pr = OxmlElement("w:pPr")
        element.insert(0, p_pr)
    jc = p_pr.find(qn("w:jc"))
    if jc is None:
        jc = OxmlElement("w:jc")
        p_pr.append(jc)
    values = {"center": "center", "left": "left", "right": "right", "both": "both"}
    jc.set(qn("w:val"), values[align])


def _set_paragraph_spacing(element, before=0, after=120, line=None):
    p_pr = element.find(qn("w:pPr"))
    if p_pr is None:
        p_pr = OxmlElement("w:pPr")
        element.insert(0, p_pr)
    spacing = p_pr.find(qn("w:spacing"))
    if spacing is None:
        spacing = OxmlElement("w:spacing")
        p_pr.append(spacing)
    spacing.set(qn("w:before"), str(before))
    spacing.set(qn("w:after"), str(after))
    if line:
        spacing.set(qn("w:line"), str(line))
        spacing.set(qn("w:lineRule"), "auto")


def _looks_like_navigation_line(text: str) -> bool:
    t = _clean_visible_text(text)
    if not t:
        return False
    # Old manual TOC/list entries: dotted leaders or ending with roman/page numbers.
    if re.search(r"\.{3,}\s*(?:[ivxlcdm]+|\d+)\s*$", t, re.I):
        return True
    if re.search(r"\s+(?:[ivxlcdm]{2,}|\d{1,3})\s*$", t, re.I) and len(t.split()) <= 14:
        if not CAPTION_RE.match(t):
            return True
    return False


def _parse_caption(text: str) -> tuple[Optional[str], str, Optional[str], str]:
    clean = _clean_visible_text(text)
    if not clean:
        return None, "", None, ""
    if SOURCE_RE.match(clean):
        return CAPTION_KIND_SOURCE, "Source", None, clean
    match = CAPTION_RE.match(clean)
    if not match:
        return None, "", None, ""
    label = match.group("label") or ""
    old_num = match.group("num")
    title = (match.group("title") or "").strip()
    norm_label = _norm(label)
    if re.match(TABLE_LABEL_RE, norm_label, re.I):
        return CAPTION_KIND_TABLE, label, old_num, title
    if re.match(PHOTO_LABEL_RE, norm_label, re.I):
        return CAPTION_KIND_PHOTO, label, old_num, title
    return CAPTION_KIND_FIGURE, label, old_num, title


def _is_real_heading(text: str, doc_type: str) -> tuple[bool, int]:
    clean = _clean_visible_text(text).replace("**", "")
    if not clean or len(clean) > 160:
        return False, 0
    norm = _norm(clean)
    if not norm:
        return False, 0
    if EXCLUDE_HEADING_RE.match(norm):
        return False, 0
    if SOURCE_RE.match(clean) or CAPTION_RE.match(clean):
        return False, 0
    if _looks_like_navigation_line(clean):
        return False, 0

    # Common academic headings.
    if re.match(r"^(introduction|introduction generale|introduction générale|conclusion|conclusion generale|conclusion générale|résumé|resume|abstract|annexes?|bibliographie|references|références)\b", clean, re.I):
        return True, 1
    if re.match(r"^(chapitre\s+([ivxlcdm]+|\d+)|partie\s+\d+|premiere partie|première partie|deuxieme partie|deuxième partie|troisieme partie|troisième partie|quatrieme partie|quatrième partie)\b", clean, re.I):
        return True, 1
    if re.match(r"^[IVXLCDM]{1,6}\s*[-.)]\s*[A-ZÀ-Ÿ]", clean):
        return True, 1
    if re.match(r"^\d{1,2}\s*[-.)]\s*[A-ZÀ-Ÿ]", clean) and len(clean.split()) <= 12:
        return True, 2
    if re.match(r"^(?:\d+|[IVXLCDM]+)\.\d+(?:\.\d+)?\s+\S", clean, re.I):
        return True, 2

    # Uppercase short headings are often sections in rough student docs.
    letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", clean)
    if len(letters) >= 5 and clean.upper() == clean and len(clean.split()) <= 12:
        return True, 1

    return False, 0


# ---------------------------------------------------------------------------
# Analyze stream
# ---------------------------------------------------------------------------

def _analyze_blocks(doc: DocxDocument, doc_type: str) -> list[Block]:
    raw_blocks = _iter_body_blocks(doc)
    blocks: list[Block] = []

    current_nav = None
    in_annexes = False
    body_started = False

    for idx, (kind, el) in enumerate(raw_blocks):
        if kind == "paragraph":
            text = _paragraph_text_from_element(el)
            clean = _clean_visible_text(text)
            norm = _norm(clean)
            is_visual = _paragraph_has_visual(el)
            caption_kind, caption_label, old_num, caption_title = _parse_caption(clean)
            is_source = caption_kind == CAPTION_KIND_SOURCE
            is_caption = caption_kind in {CAPTION_KIND_TABLE, CAPTION_KIND_FIGURE, CAPTION_KIND_PHOTO}

            nav_kind = None
            for nk, rx in NAV_HEADING_PATTERNS.items():
                if rx.match(norm):
                    nav_kind = nk
                    break

            # Navigation zones are turned on by their heading and stop when a real
            # body heading starts. We keep the heading itself.
            if nav_kind:
                current_nav = nav_kind
            elif current_nav and BODY_START_RE.match(norm) and not _looks_like_navigation_line(clean):
                current_nav = None
                body_started = True

            if ANNEX_RE.match(norm):
                in_annexes = True
                current_nav = None
                body_started = True

            if BODY_START_RE.match(norm) and current_nav is None:
                body_started = True

            is_heading, heading_level = _is_real_heading(clean, doc_type)
            if current_nav is not None and not nav_kind:
                is_heading = False
                heading_level = 0

            block = Block(
                index=idx,
                element=el,
                kind="paragraph",
                text=clean,
                nav_kind=nav_kind,
                in_navigation=current_nav is not None and not body_started or current_nav is not None,
                in_annexes=in_annexes,
                is_visual=is_visual,
                is_caption=is_caption,
                caption_kind=caption_kind if is_caption else None,
                caption_label=caption_label,
                caption_old_num=old_num,
                caption_title=caption_title,
                is_source=is_source,
                is_heading=is_heading,
                heading_level=heading_level,
            )
        else:
            block = Block(
                index=idx,
                element=el,
                kind="table",
                text="",
                in_navigation=current_nav is not None,
                in_annexes=in_annexes,
            )
        blocks.append(block)

    # Second pass: fix in_navigation for blocks between a nav heading and the
    # next major non-navigation heading.
    active_nav = None
    for b in blocks:
        if b.nav_kind:
            active_nav = b.nav_kind
            b.in_navigation = False  # the heading line remains a heading
            continue
        if active_nav and b.kind == "paragraph":
            if b.is_heading and not b.is_caption and not b.is_source and not _looks_like_navigation_line(b.text):
                active_nav = None
            elif not b.is_visual:
                b.in_navigation = True
        elif active_nav and b.kind == "table":
            b.in_navigation = True

    return blocks


def _find_nearby_object_for_caption(blocks: list[Block], caption_idx: int, target: str) -> Optional[int]:
    """Find the nearest suitable object block for a caption.

    We look around max 3 body blocks, never crossing another caption/object or a
    heading. This avoids attaching a figure caption to the wrong image three
    paragraphs away.
    """
    source = blocks[caption_idx]
    if source.in_navigation:
        return None

    def good(candidate: Block) -> bool:
        if candidate.in_navigation:
            return False
        if target == CAPTION_KIND_TABLE:
            return candidate.kind == "table"
        return candidate.kind == "paragraph" and candidate.is_visual

    best = None
    best_dist = 999

    for direction in (-1, 1):
        walked = 0
        pos = caption_idx + direction
        while 0 <= pos < len(blocks) and walked < 4:
            candidate = blocks[pos]
            if candidate.nav_kind or (candidate.is_heading and not candidate.is_caption):
                break
            if candidate.is_caption and pos != caption_idx:
                break
            if candidate.kind == "table" and target != CAPTION_KIND_TABLE:
                break
            if candidate.is_visual and target == CAPTION_KIND_TABLE:
                break
            if good(candidate):
                dist = abs(pos - caption_idx)
                if dist < best_dist:
                    best = pos
                    best_dist = dist
                break
            # Ignore blanks and source lines while searching but stop at long narrative.
            if candidate.kind == "paragraph":
                text = candidate.text
                if text and not candidate.is_source and len(text.split()) > 12:
                    break
            walked += 1
            pos += direction
    return best


def _build_registries(blocks: list[Block], doc_type: str):
    table_entries: list[RegistryEntry] = []
    figure_entries: list[RegistryEntry] = []
    annex_entries: list[RegistryEntry] = []
    heading_entries: list[tuple[int, str]] = []

    used_objects: set[int] = set()
    used_captions: set[int] = set()

    # Headings for TOC.
    seen_headings = set()
    for b in blocks:
        if b.kind != "paragraph" or b.in_navigation or b.is_caption or b.is_source or b.is_visual:
            continue
        if b.is_heading:
            title = _clean_visible_text(b.text)
            key = _norm(title)
            if key and key not in seen_headings:
                seen_headings.add(key)
                heading_entries.append((max(1, b.heading_level), title))

    # Captions are the source of numbering. We only register captions associated
    # with actual nearby objects. Uncaptioned objects remain preserved in the doc,
    # but are not invented into lists.
    table_counter = 1
    figure_counter = 1
    annex_photo_counter = 1

    for i, b in enumerate(blocks):
        if not b.is_caption or b.in_navigation:
            continue

        if b.caption_kind == CAPTION_KIND_TABLE:
            obj_idx = _find_nearby_object_for_caption(blocks, i, CAPTION_KIND_TABLE)
            # If the table object is not close enough, keep the explicit caption
            # as a table entry anyway. Student DOCX files often contain a native
            # table moved by anchoring/spacing, and dropping the caption is worse
            # than keeping a clean list entry. We still never invent a caption for
            # a table without a user caption.
            if obj_idx is not None and obj_idx in used_objects:
                obj_idx = None
            in_annex = b.in_annexes or (obj_idx is not None and blocks[obj_idx].in_annexes)
            entry = RegistryEntry(
                kind="table",
                number=table_counter,
                title=b.caption_title or "",
                caption_block=i,
                object_block=obj_idx,
                old_num=b.caption_old_num,
                old_label=b.caption_label,
                section="annexes" if in_annex else "body",
            )
            table_entries.append(entry)
            if obj_idx is not None:
                used_objects.add(obj_idx)
            used_captions.add(i)
            table_counter += 1
            continue

        if b.caption_kind in {CAPTION_KIND_FIGURE, CAPTION_KIND_PHOTO}:
            obj_idx = _find_nearby_object_for_caption(blocks, i, CAPTION_KIND_FIGURE)
            # Same philosophy as tables: do not turn every image into a figure,
            # but an explicit Figure/Schéma/Graphique caption is kept and
            # renumbered even if the nearby object is hard to detect (anchored
            # Office diagrams and floating pictures are common).
            if obj_idx is not None and obj_idx in used_objects:
                obj_idx = None
            in_annex = b.in_annexes or (obj_idx is not None and blocks[obj_idx].in_annexes)
            if in_annex:
                entry = RegistryEntry(
                    kind="photo" if b.caption_kind == CAPTION_KIND_PHOTO else "figure",
                    number=annex_photo_counter,
                    title=b.caption_title or "",
                    caption_block=i,
                    object_block=obj_idx,
                    old_num=b.caption_old_num,
                    old_label=b.caption_label,
                    section="annexes",
                )
                annex_entries.append(entry)
                annex_photo_counter += 1
            else:
                entry = RegistryEntry(
                    kind="figure",
                    number=figure_counter,
                    title=b.caption_title or "",
                    caption_block=i,
                    object_block=obj_idx,
                    old_num=b.caption_old_num,
                    old_label=b.caption_label,
                    section="body",
                )
                figure_entries.append(entry)
                figure_counter += 1
            if obj_idx is not None:
                used_objects.add(obj_idx)
            used_captions.add(i)

    return heading_entries, table_entries, figure_entries, annex_entries


# ---------------------------------------------------------------------------
# Rendering / cleanup
# ---------------------------------------------------------------------------

def _should_build_lists(doc_type: str, blocks: list[Block], table_entries, figure_entries):
    has_src_fig_list = any(b.nav_kind == NAV_FIGURES for b in blocks)
    has_src_tbl_list = any(b.nav_kind == NAV_TABLES for b in blocks)
    if doc_type == "demande":
        return False, False
    if doc_type == "expose":
        return has_src_tbl_list and bool(table_entries), has_src_fig_list and bool(figure_entries)
    return bool(table_entries), bool(figure_entries)


def _rewrite_caption_numbers(blocks: list[Block], table_entries, figure_entries, annex_entries):
    figure_map: dict[str, str] = {}
    table_map: dict[str, str] = {}

    def rewrite(entry: RegistryEntry):
        if entry.caption_block is None:
            return
        b = blocks[entry.caption_block]
        title = _clean_visible_text(entry.title)
        if entry.kind == "table":
            new_text = f"Tableau {entry.number} : {title}" if title else f"Tableau {entry.number}"
            if entry.old_num:
                table_map[str(entry.old_num)] = str(entry.number)
        elif entry.section == "annexes":
            # Keep user type for annexes. Do not force annex photos into the main
            # figure sequence. If it was Photo, keep Photo; otherwise keep Figure.
            label = "Photo" if _norm(entry.old_label).startswith("photo") or entry.kind == "photo" else "Figure"
            new_text = f"{label} {entry.number} : {title}" if title else f"{label} {entry.number}"
        else:
            new_text = f"Figure {entry.number} : {title}" if title else f"Figure {entry.number}"
            if entry.old_num:
                figure_map[str(entry.old_num)] = str(entry.number)
        _set_paragraph_text_from_element(b.element, new_text)
        _apply_run_font_to_element(b.element, size=12, bold=False, italic=True)
        _set_paragraph_alignment(b.element, "center" if entry.kind != "table" else "left")
        _set_paragraph_spacing(b.element, before=60, after=80)

    for e in table_entries:
        rewrite(e)
    for e in figure_entries:
        rewrite(e)
    for e in annex_entries:
        rewrite(e)

    return table_map, figure_map


def _safe_update_references(blocks: list[Block], table_map: dict[str, str], figure_map: dict[str, str]):
    if not table_map and not figure_map:
        return

    def replace_refs(text: str) -> str:
        def repl_fig(m):
            num = m.group(2)
            return f"{m.group(1)} {figure_map.get(num, num)}"

        def repl_tbl(m):
            num = m.group(2)
            return f"{m.group(1)} {table_map.get(num, num)}"

        if figure_map:
            text = re.sub(r"\b(Figure|figure|Fig\.|fig\.)\s+([0-9]+)\b", repl_fig, text)
        if table_map:
            text = re.sub(r"\b(Tableau|tableau|Table|table)\s+([0-9]+)\b", repl_tbl, text)
        return text

    for b in blocks:
        if b.kind != "paragraph" or b.is_visual or b.is_caption or b.in_navigation:
            continue
        original = b.text
        if not original:
            continue
        updated = replace_refs(original)
        if updated != original:
            _set_paragraph_text_from_element(b.element, updated)
            _apply_run_font_to_element(b.element, size=12)


def _cleanup_markers_and_styles(blocks: list[Block], doc_type: str):
    for b in blocks:
        if b.kind != "paragraph":
            continue
        if b.is_visual:
            # Do not rewrite visual paragraphs. Styling the runs is safe enough.
            _apply_run_font_to_element(b.element, size=12)
            continue

        text = _paragraph_text_from_element(b.element)
        clean = _clean_visible_text(text)
        if clean != text.strip() and not b.is_caption:
            _set_paragraph_text_from_element(b.element, clean)

        # Static text styling. Keep it light; source structure is primary.
        if b.is_heading or b.nav_kind:
            _apply_run_font_to_element(b.element, size=13 if b.heading_level <= 1 else 12, bold=True, italic=False)
            _set_paragraph_alignment(b.element, "center" if b.heading_level <= 1 or b.nav_kind else "left")
            _set_paragraph_spacing(b.element, before=120, after=120)
        elif b.is_source:
            _apply_run_font_to_element(b.element, size=10, bold=False, italic=True)
            _set_paragraph_alignment(b.element, "left")
        elif b.is_caption:
            _apply_run_font_to_element(b.element, size=12, bold=False, italic=True)
        else:
            _apply_run_font_to_element(b.element, size=12)
            _set_paragraph_spacing(b.element, before=0, after=80, line=360)


def _replace_navigation_section(doc: DocxDocument, blocks: list[Block], nav_kind: str, lines: list[str], create_if_missing: bool = False):
    """Replace old manual entries after a nav heading with clean static entries.

    We preserve the nav heading paragraph and remove only the stale entries until
    the next navigation/body section. If the source did not have the section and
    create_if_missing is False, nothing is created.
    """
    heading_block = next((b for b in blocks if b.nav_kind == nav_kind), None)
    if heading_block is None:
        if not create_if_missing or not lines:
            return
        # Insert before the first body heading if possible, otherwise at start.
        target = next((b for b in blocks if b.is_heading and not b.in_navigation), blocks[0] if blocks else None)
        if target is None:
            return
        p = OxmlElement("w:p")
        target.element.addprevious(p)
        _set_paragraph_text_from_element(p, _nav_title(nav_kind))
        heading_el = p
    else:
        heading_el = heading_block.element

    # Remove existing entry blocks directly after the heading while they are old
    # nav/list content. Stop at any body heading/visual/table.
    el = heading_el.getnext()
    while el is not None:
        next_el = el.getnext()
        if el.tag == qn("w:p"):
            text = _clean_visible_text(_paragraph_text_from_element(el))
            norm = _norm(text)
            if not text:
                _remove_element(el)
                el = next_el
                continue
            # Stop at next nav heading or real body heading.
            if any(rx.match(norm) for rx in NAV_HEADING_PATTERNS.values()) or BODY_START_RE.match(norm) or ANNEX_RE.match(norm):
                break
            # Old list entries, stale TOC lines, captions in lists.
            _remove_element(el)
        elif el.tag == qn("w:tbl"):
            # Lists should not contain native content tables. Stop to avoid data loss.
            break
        else:
            break
        el = next_el

    # Insert entries in the desired order after heading.
    insert_after = heading_el
    for line in reversed(list(lines)):
        pass
    # Easier: insert one after another using last inserted element.
    insert_after = heading_el
    for line in lines:
        new_p = _insert_paragraph_after_element(insert_after, line)
        _apply_run_font_to_element(new_p, size=12, bold=False, italic=False)
        _set_paragraph_alignment(new_p, "left")
        _set_paragraph_spacing(new_p, before=0, after=60)
        insert_after = new_p

    _apply_run_font_to_element(heading_el, size=13, bold=True, italic=False)
    _set_paragraph_alignment(heading_el, "center")


def _nav_title(nav_kind: str) -> str:
    return {
        NAV_TOC: "TABLE DES MATIÈRES",
        NAV_FIGURES: "LISTE DES FIGURES",
        NAV_TABLES: "LISTE DES TABLEAUX",
        NAV_IMAGES: "LISTE DES ILLUSTRATIONS",
        NAV_ABBREVIATIONS: "LISTE DES ABRÉVIATIONS",
    }.get(nav_kind, nav_kind.upper())


def _build_toc_lines(heading_entries: list[tuple[int, str]], doc_type: str) -> list[str]:
    lines = []
    seen = set()
    for level, title in heading_entries:
        clean = _clean_visible_text(title)
        norm = _norm(clean)
        if not norm or norm in seen:
            continue
        if EXCLUDE_HEADING_RE.match(norm):
            continue
        # Exposé: keep TOC light; do not flood it with every small numbered point.
        if doc_type == "expose" and level > 1:
            continue
        seen.add(norm)
        indent = "    " * max(0, min(level - 1, 2))
        lines.append(f"{indent}{clean}")
    return lines


def _format_list_entries(entries: list[RegistryEntry], kind: str) -> list[str]:
    lines = []
    for e in entries:
        title = _clean_visible_text(e.title)
        if not title:
            continue
        if kind == "table":
            lines.append(f"Tableau {e.number} : {title}")
        else:
            lines.append(f"Figure {e.number} : {title}")
    return lines


def _normalize_tables(doc: DocxDocument):
    # Keep tables native. Only safe typography. No orientation/layout decision.
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    try:
                        for run in paragraph.runs:
                            run.font.name = "Times New Roman"
                            run.font.size = Pt(10)
                    except Exception:
                        pass


def _save_preserved(source_path: str, output_path: str):
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_path, output_path)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def can_use_native_preserve(data: dict) -> bool:
    doc_type = str((data or {}).get("document_type") or "").strip()
    source_path = (data or {}).get("source_file_path") or (data or {}).get("file_path")
    if doc_type not in ACADEMIC_NATIVE_TYPES:
        return False
    if not source_path:
        return False
    if not str(source_path).lower().endswith(".docx"):
        return False
    return os.path.exists(str(source_path))


def generate_native_preserve_docx(data: dict, output_path: str) -> str:
    """Create an academic DOCX by preserving the source package.

    This function is intentionally conservative: it keeps all native content and
    only rewrites captions/lists/headings where that is safe. If anything fails,
    the caller should fall back to the classic builder.
    """
    if not can_use_native_preserve(data):
        raise ValueError("native preserve is not available for this input")

    doc_type = str(data.get("document_type"))
    source_path = str(data.get("source_file_path") or data.get("file_path"))

    _save_preserved(source_path, output_path)
    doc = Document(output_path)

    blocks = _analyze_blocks(doc, doc_type)
    heading_entries, table_entries, figure_entries, annex_entries = _build_registries(blocks, doc_type)

    table_map, figure_map = _rewrite_caption_numbers(blocks, table_entries, figure_entries, annex_entries)
    _safe_update_references(blocks, table_map, figure_map)
    _cleanup_markers_and_styles(blocks, doc_type)
    _normalize_tables(doc)

    # Rebuild navigation pages conservatively. We create list pages only for the
    # academic types that require them, or if the source already had them for expose.
    build_tables, build_figures = _should_build_lists(doc_type, blocks, table_entries, figure_entries)

    toc_lines = _build_toc_lines(heading_entries, doc_type)
    if doc_type != "demande" and toc_lines:
        _replace_navigation_section(
            doc,
            blocks,
            NAV_TOC,
            toc_lines,
            create_if_missing=doc_type in {"memoire", "rapport_stage", "rapport_projet"},
        )
    if build_figures:
        _replace_navigation_section(
            doc,
            blocks,
            NAV_FIGURES,
            _format_list_entries(figure_entries, "figure"),
            create_if_missing=doc_type in ILLUSTRATION_LIST_TYPES,
        )
    if build_tables:
        _replace_navigation_section(
            doc,
            blocks,
            NAV_TABLES,
            _format_list_entries(table_entries, "table"),
            create_if_missing=doc_type in ILLUSTRATION_LIST_TYPES,
        )

    doc.save(output_path)
    return output_path
