"""
Gestionnaire de contenu avancé : figures, tableaux, images.
"""

import json
import base64
import re
from pathlib import Path

from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml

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

    def __init__(self, source_file_path=None):
        self.last_heading = None
        self.analyzer = ContentAnalyzer()
        self._seq_counters = {}

        self.table_manager = TableManager(source_file_path=source_file_path)
        self.image_manager = ImageManager()
        self._native_object_counter = 100000
        self._recent_caption_keys = []
        self._annex_mode = False

    def set_annex_mode(self, enabled=True):
        """Active le mode ANNEXES : transport fidèle, sans renumérotation."""
        self._annex_mode = bool(enabled)

    def is_annex_mode(self):
        return bool(getattr(self, "_annex_mode", False))

    def _add_annex_plain_caption(self, doc, caption, kind="figure"):
        """Conserve une légende d'annexe comme texte simple, sans champ SEQ."""
        caption = str(caption or "").strip()
        if not caption:
            return None
        p = doc.add_paragraph(caption)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if kind == "figure" else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_together = True
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            if kind == "figure":
                run.font.italic = True
        return p

    def _plain_marker_text(self, text):
        t = str(text or "").strip().replace("\u00a0", " ")
        t = re.sub(r"^\s*[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", t)
        t = t.replace("**", "").replace("__", "")
        t = re.sub(r"^\s*\*\s*", "", t)
        t = re.sub(r"\s+", " ", t).strip()
        return t

    def _looks_like_source_text(self, text):
        return bool(re.match(r"^Source\s*[:：]\s*\S", self._plain_marker_text(text), re.I))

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

    def add_content(self, doc, text, preserve=False):

        if not isinstance(text, str):
            return

        text = text.strip()

        if not text:
            return

        # évite captions seules injectées comme paragraphes
        if text.startswith("caption="):
            return

        # Source : doit rester une note discrète, jamais une puce ni du markdown visible.
        if self._looks_like_source_text(text):
            self._add_source(doc, text)
            return

        if "[TABLEAU]" in text:
            text = text.replace("[TABLEAU]", "[TABLE]", 1)

        if "[OBJECT]" in text:
            self._add_native_object(doc, text)

        elif "[FIGURE]" in text:
            self._add_figure(doc, text)

        elif "[TABLE]" in text:
            self._add_table(doc, text)

        elif "[IMAGE]" in text:
            self._add_image(doc, text)

        elif "[SOURCE]" in text:
            self._add_source(doc, self._parse_meta(text, "source"))

        else:
            from .style_manager import add_para
            add_para(doc, text, preserve=preserve)

    # =====================
    # LANDSCAPE
    # =====================

    def needs_landscape(self, text):

        if not isinstance(text, str):
            return False

        normalized = text.replace("[TABLEAU]", "[TABLE]")
        if "[OBJECT]" in normalized:
            return "landscape=1" in normalized.lower()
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
                "caption": caption,
                "original_width_cm": self._parse_meta(block, "original_width_cm") or self._parse_meta(block, "width_cm"),
                "original_height_cm": self._parse_meta(block, "original_height_cm") or self._parse_meta(block, "height_cm"),
            })

            if caption:
                captions.append(caption.strip())

        inserted = False

        for img in images:

            if not img["src"]:
                continue

            try:
                self.image_manager.insert_image(
                    doc,
                    img["src"],
                    original_width_cm=img.get("original_width_cm"),
                    original_height_cm=img.get("original_height_cm"),
                )
                inserted = True
            except Exception as e:
                print(f"⚠️ Erreur insertion image galerie: {e}")

        if not inserted:
            return

        if self.is_annex_mode():
            # En annexe : aucune légende globale ni renumérotation automatique.
            for cap in captions:
                self._add_annex_plain_caption(doc, cap, kind="figure")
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

    def _strip_existing_caption_prefix(self, text):

        text = str(text or "").strip()
        # Retire seulement le préfixe de légende technique, sans supprimer un
        # mot qui fait partie du vrai titre (ex. « Tableau des solutions »).
        text = re.sub(
            r'^\s*(Tableau|Table|Figure|Fig\.|Image|Photo|Sch[ée]ma)\s+\d+\s*[:\.\-–—]?\s*',
            '',
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r'^\s*(Tableau|Table|Figure|Fig\.|Image|Photo|Sch[ée]ma)\s*[:\.\-–—]\s*',
            '',
            text,
            flags=re.IGNORECASE,
        )
        return text.strip()

    def _format_caption(self, text):

        if not text:
            return ""

        text = self._strip_existing_caption_prefix(text)
        if not text:
            return "[Titre à compléter]"

        # Ne pas modifier les placeholders visibles.
        if text.startswith("[") and text.endswith("]"):
            return text

        text = str(text).strip()
        if text:
            text = text[0].upper() + text[1:]

        return text

    def _caption_norm_key(self, kind, desc):
        text = self._format_caption(desc)
        text = re.sub(r"\s+", " ", str(text or "").strip().lower())
        return f"{kind}:{text}"

    def _remember_caption(self, kind, desc):
        key = self._caption_norm_key(kind, desc)
        if key in self._recent_caption_keys[-6:]:
            return False
        self._recent_caption_keys.append(key)
        if len(self._recent_caption_keys) > 12:
            self._recent_caption_keys = self._recent_caption_keys[-12:]
        return True

    def add_figure_caption(self, doc, desc):
        return self._add_figure_caption_paragraph(doc, desc)

    def add_table_caption(self, doc, desc):
        return self._add_table_caption_paragraph(doc, desc)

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
        instrText.text = f' SEQ {seq_type} \\r {current_num} \\* ARABIC '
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

        desc = self._format_caption(desc)
        if not desc or not self._remember_caption("figure", desc):
            return None

        p = doc.add_paragraph()

        run = p.add_run("Figure ")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.italic = True
        run.font.bold = True

        self._add_seq_field(p, "Figure")

        run = p.add_run(f" : {desc}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.italic = True
        run.font.bold = True

        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_together = True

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

        desc = self._format_caption(desc)
        if not desc or not self._remember_caption("tableau", desc):
            return None

        p = doc.add_paragraph()

        run = p.add_run("Tableau ")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.bold = True

        self._add_seq_field(p, "Tableau")

        run = p.add_run(f" : {desc}")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.bold = True

        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True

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
        """Lit une métadonnée ligne par ligne : caption=, src=, source=.
        Évite que caption= capture aussi tout le data= du tableau.
        """
        if not isinstance(text, str):
            return ""
        prefix = f"{key}="
        for line in text.splitlines():
            line = line.strip()
            if line.lower().startswith(prefix.lower()):
                return line.split("=", 1)[1].strip()
        return ""

    # =====================
    # FIGURE
    # =====================

    def _add_figure(self, doc, text):

        caption = self._parse_meta(text, "caption")
        if caption:
            caption = self._format_caption(caption)
            self._add_figure_caption_paragraph(doc, caption)

    # =====================
    # TABLE SOURCE / TAIL EXTRACTION
    # =====================

    def _split_table_row_cells(self, line):
        line = str(line or "").strip()
        if "|" in line:
            return [c.strip() for c in line.split("|")]
        if "\t" in line:
            return [c.strip() for c in line.split("\t")]
        return [line]

    def _extract_source_and_tail_from_table_block(self, text):
        """Récupère Source + contenu aval accidentellement encodé dans data=.

        Exemple rencontré :
        Source : données ... | | 
        Essences forestières | | 
        L’essence forestier ici ... | | 

        La source doit sortir du tableau ; les lignes suivantes ne doivent pas
        disparaître ni rester dans le tableau.
        """
        source = ""
        tail = []
        if not isinstance(text, str):
            return source, tail

        m = re.search(r"^data=(.+)$", text, flags=re.I | re.M | re.S)
        if not m:
            return source, tail

        raw = m.group(1)
        seen_source = False
        for raw_line in raw.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower().strip()
            if low.startswith(("caption=", "src=", "ref=", "source=")):
                break
            cells = [c for c in self._split_table_row_cells(line) if c.strip()]
            visible = " ".join(cells).strip()
            if not visible:
                continue
            if re.match(r"^source\s*[:：]", visible, flags=re.I):
                source = re.sub(r"^source\s*[:：]\s*", "", visible, flags=re.I).strip()
                seen_source = True
                continue
            if seen_source:
                # Les marqueurs structuraux seront traités par le routeur normal.
                if visible.startswith(("[TABLE]", "[IMAGE]", "[FIGURE]", "[H1]", "[H2]", "[H3]")):
                    break
                # Si une nouvelle légende de tableau/figure apparaît, on ne la
                # transforme pas ici afin d'éviter les doublons.
                if re.match(r"^(tableau|table|figure|fig\.|image|photo)\s*\d+\s*[:.\-–—]", visible, flags=re.I):
                    break
                tail.append(visible)
        return source, tail

    # =====================
    # TABLE
    # =====================

    def _add_table(self, doc, text):

        caption = self._parse_meta(text, "caption")
        caption_para = None
        source_from_data, tail_lines = self._extract_source_and_tail_from_table_block(text)

        if caption:
            if self.is_annex_mode():
                caption_para = self._add_annex_plain_caption(doc, caption, kind="table")
            else:
                caption = self._format_caption(caption)
                caption_para = self._add_table_caption_paragraph(doc, caption)
                if caption_para is not None:
                    caption_para.paragraph_format.keep_with_next = True

        try:
            table = self.table_manager.create_table(doc, text, preserve_strict=self.is_annex_mode())
            if table is None and caption_para is None and caption:
                from .style_manager import add_para
                add_para(doc, caption, preserve=True)
        except Exception as e:
            print(f"⚠️ Erreur création tableau: {e}")

        source = self._parse_meta(text, "source") or source_from_data

        if source:
            self._add_source(doc, source)

        # Si Word avait encodé du texte normal dans les dernières lignes du
        # tableau après la source, on le remet dehors pour respecter le document
        # utilisateur. Les vraies nouvelles légendes/figures sont stoppées plus
        # haut dans _extract_source_and_tail_from_table_block pour éviter les doublons.
        if tail_lines:
            from .style_manager import add_para
            for tail in tail_lines:
                clean_tail = str(tail or "").strip()
                # Évite de sortir des puces/lignes de tableau sous le tableau
                # lorsque la frontière Source/tableau a été mal estimée.
                if clean_tail and not self._looks_like_table_tail_line(clean_tail):
                    add_para(doc, clean_tail, preserve=False)

    # =====================
    # SOURCE TABLEAU
    # =====================

    def _add_source(self, doc, source):
        source = self._plain_marker_text(source)
        if not source:
            return None
        source = re.sub(r"^source\s*[:：]\s*", "", source, flags=re.IGNORECASE).strip()
        if "|" in source:
            source = next((c.strip() for c in source.split("|") if c.strip()), source).strip()
        source = re.sub(r"(?:\s*\|\s*)+$", "", source).strip()
        source = source.replace("**", "").replace("*", "").strip()

        p = doc.add_paragraph(f"Source : {source}")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(0)
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.keep_together = True
        p.paragraph_format.widow_control = True

        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)
            run.font.italic = True
            run.font.bold = False

        return p

    # =====================
    # NATIVE WORD OBJECT SAFETY
    # =====================

    def _next_native_object_id(self):
        self._native_object_counter += 1
        return str(self._native_object_counter)

    def _next_native_object_hex_id(self):
        self._native_object_counter += 1
        return f"{self._native_object_counter:08X}"[-8:]

    def _native_xml_has_unsafe_relationships(self, xml):
        """Détecte les objets natifs qui référencent les relations du DOCX source.

        Quand un bloc XML contient r:embed / r:id / r:link, il dépend souvent
        d'un fichier ou d'une relation présente dans le document source mais
        absente du document final. L'injecter tel quel peut déclencher le
        message Word « contenu illisible ».
        """
        if not xml:
            return False
        unsafe_patterns = (
            r'\br:embed\s*=',
            r'\br:link\s*=',
            r'\br:id\s*=',
            r'\bo:relid\s*=',
            r'\bv:imagedata\b',
        )
        return any(re.search(pattern, xml, flags=re.IGNORECASE) for pattern in unsafe_patterns)

    def _sanitize_native_xml_ids(self, xml):
        """Rend uniques les identifiants Word les plus sensibles."""
        if not xml:
            return xml

        def replace_numeric_id(match):
            return match.group(1) + self._next_native_object_id() + match.group(2)

        xml = re.sub(r'(<wp:docPr\b[^>]*\bid=")[^"]+(")', replace_numeric_id, xml)
        xml = re.sub(r'(<pic:cNvPr\b[^>]*\bid=")[^"]+(")', replace_numeric_id, xml)

        def replace_hex_id(match):
            return f'{match.group(1)}="{self._next_native_object_hex_id()}"'

        xml = re.sub(
            r'\b(wp14:anchorId|wp14:editId|w14:paraId|w14:textId)="[^"]+"',
            replace_hex_id,
            xml
        )
        return xml

    def _looks_like_table_tail_line(self, text):
        t = str(text or '').strip()
        if not t:
            return False
        if re.match(r'^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+', t):
            return True
        if '|' in t or '\t' in t:
            return True
        return False

    # =====================
    # NATIVE WORD OBJECT
    # =====================

    def _add_native_object(self, doc, text):
        xml_b64 = self._parse_meta(text, "xml_b64")
        if not xml_b64:
            return None
        try:
            xml = base64.b64decode(xml_b64.encode('ascii')).decode('utf-8')

            # Sécurité : ne pas injecter de XML qui dépend des relations du
            # DOCX source. Cela conserve les objets natifs simples, mais évite
            # le message Word « contenu illisible ».
            if self._native_xml_has_unsafe_relationships(xml):
                print("⚠️ Objet Word natif ignoré : relations internes non sécurisées.")
                return None

            xml = self._sanitize_native_xml_ids(xml)
            element = parse_xml(xml)
            doc._body._element.insert_element_before(element, 'w:sectPr')
            return element
        except Exception as e:
            print(f"⚠️ Erreur insertion objet Word natif: {e}")
            return None

    # =====================
    # IMAGE
    # =====================

    def _add_image(self, doc, text):

        src = self._parse_meta(text, "src")
        caption = self._parse_meta(text, "caption")
        original_width_cm = self._parse_meta(text, "original_width_cm") or self._parse_meta(text, "width_cm")
        original_height_cm = self._parse_meta(text, "original_height_cm") or self._parse_meta(text, "height_cm")
        orientation = self._parse_meta(text, "orientation") or ("landscape" if "landscape=1" in str(text).lower() else "portrait")

        if not src:
            if caption:
                if self.is_annex_mode():
                    self._add_annex_plain_caption(doc, caption, kind="figure")
                else:
                    self._add_figure_caption_paragraph(doc, caption)
            return

        try:
            self.image_manager.insert_image(doc, src, original_width_cm=original_width_cm, original_height_cm=original_height_cm, orientation=orientation)
            if caption:
                if self.is_annex_mode():
                    self._add_annex_plain_caption(doc, caption, kind="figure")
                else:
                    self._add_figure_caption_paragraph(doc, caption)
        except Exception as e:
            print(f"⚠️ Erreur insertion image: {e}")
            doc.add_paragraph("[Image introuvable]")
            if caption:
                if self.is_annex_mode():
                    self._add_annex_plain_caption(doc, caption, kind="figure")
                else:
                    self._add_figure_caption_paragraph(doc, caption)
