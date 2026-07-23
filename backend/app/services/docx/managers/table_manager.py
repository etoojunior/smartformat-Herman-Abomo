"""Gestionnaire de tableaux : préservation prioritaire + adaptation prudente.

Règles SmartFormat :
- ne jamais réécrire/corriger le contenu des tableaux ;
- réutiliser le tableau source quand le fichier original est disponible ;
- adapter seulement la police/largeur/orientation pour éviter les débordements ;
- ne pas casser la pagination avec des sections paysage inutiles.
"""

import os
import re
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.table import Table
import unicodedata


class TableManager:
    # Patch minimal commun : préserver le tableau source d'abord.
    # Police réduite uniquement quand le tableau est réellement large.
    DEFAULT_FONT_SIZE = 11
    COMPACT_FONT_SIZE = 10
    MIN_FONT_SIZE = 9

    # Paysage très exceptionnel : par défaut on reste en portrait et on laisse
    # les lignes s'allonger vers le bas. Ces seuils élevés évitent les bascules
    # inutiles sur les tableaux simples/moyens.
    LANDSCAPE_COL_THRESHOLD = 10
    LANDSCAPE_MEDIUM_COL_THRESHOLD = 8
    LANDSCAPE_CELL_THRESHOLD = 80
    LANDSCAPE_AVG_ROW_THRESHOLD = 240

    def __init__(self, source_file_path=None):
        self.source_file_path = source_file_path
        self._source_doc = None
        self._native_id_counter = 200000

    # =====================================================
    # PUBLIC API
    # =====================================================

    def needs_landscape(self, text):
        """Décide l'orientation uniquement à partir de la source utilisateur.

        SmartFormat ne doit plus basculer un tableau en paysage parce qu'il est
        large ou possède beaucoup de colonnes. Si le parser a détecté que le
        tableau provenait d'une section paysage, il ajoute landscape=1 ou
        orientation=landscape dans le bloc [TABLE]. Sinon on reste en portrait.
        """
        normalized = str(text or "").lower()
        return (
            "landscape=1" in normalized
            or "orientation=landscape" in normalized
            or "orientation=paysage" in normalized
        )

    def create_table(self, doc, text, preserve_strict=False):
        data = self._parse_data(text)
        if not data:
            return None

        # Priorité : si le tableau source est disponible, on le recopie au lieu
        # de le reconstruire. Le contenu utilisateur et la structure du tableau
        # sont donc conservés au maximum.
        ref = self._parse_ref(text)
        if ref is not None:
            copied = self._copy_source_table(doc, ref, data, preserve_strict=preserve_strict)
            if copied is not None:
                return copied

        rows = len(data)
        cols = max(len(row) for row in data)
        table = doc.add_table(rows=rows, cols=cols)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        self._prepare_table_layout(table)
        self._apply_relative_column_widths(table, data)

        font_size = self._font_size_for_table(rows, cols, data)
        self._fill_table(table, data, font_size)
        self._allow_table_page_breaks(table)
        return table

    def create_landscape_section(self, doc):
        # CONTINUOUS limite les pages vides inutiles ; Word peut quand même
        # commencer une nouvelle page si l'orientation change, ce qui est normal.
        section = doc.add_section(WD_SECTION.CONTINUOUS)
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Cm(29.7)
        section.page_height = Cm(21.0)
        section.top_margin = Cm(1.6)
        section.bottom_margin = Cm(1.6)
        section.left_margin = Cm(1.2)
        section.right_margin = Cm(1.2)
        self._continue_page_numbering(section)
        return section

    def create_portrait_section(self, doc):
        section = doc.add_section(WD_SECTION.CONTINUOUS)
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        self._continue_page_numbering(section)
        return section

    # =====================================================
    # SOURCE TABLE COPY
    # =====================================================

    def _safe_source_path(self):
        if not self.source_file_path:
            return None
        path = Path(str(self.source_file_path))
        if not path.is_absolute():
            path = Path.cwd() / path
        try:
            if path.exists() and path.suffix.lower() == ".docx":
                return path
        except Exception:
            pass
        return None

    def _get_source_doc(self):
        if self._source_doc is not None:
            return self._source_doc
        path = self._safe_source_path()
        if not path:
            return None
        try:
            self._source_doc = Document(str(path))
            return self._source_doc
        except Exception:
            return None

    def _row_visible_text(self, row):
        try:
            return " ".join(str(c.text or "").strip() for c in row.cells if str(c.text or "").strip()).strip()
        except Exception:
            return ""

    def _trim_table_to_data_rows(self, table, expected_rows):
        """Supprime seulement les fausses lignes de fin clairement hors tableau.

        Ancienne logique trop agressive : elle coupait à expected_rows et pouvait
        supprimer du contenu réel lorsque le parser avait sous-estimé le nombre
        de lignes. Maintenant, on retire uniquement les lignes finales qui
        commencent par Source ou ressemblent à une légende/section suivante.
        """
        try:
            while len(table.rows) > 0:
                txt = self._row_visible_text(table.rows[-1])
                if not txt:
                    break
                if re.match(r"^source\s*[:：]", txt, re.I) or re.match(r"^(figure|fig\.|image|photo|sch[ée]ma|tableau|table)\s*\d+\s*[:.\-–—]", txt, re.I):
                    tr = table.rows[-1]._tr
                    tr.getparent().remove(tr)
                    continue
                break
        except Exception:
            pass

    def _next_native_id(self):
        self._native_id_counter += 1
        return str(self._native_id_counter)

    def _next_native_hex_id(self):
        self._native_id_counter += 1
        return f"{self._native_id_counter:08X}"[-8:]

    def _xml_has_unsafe_relationships(self, xml):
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
        if not xml:
            return xml

        def replace_numeric_id(match):
            return match.group(1) + self._next_native_id() + match.group(2)

        xml = re.sub(r'(<wp:docPr\b[^>]*\bid=")[^"]+(")', replace_numeric_id, xml)
        xml = re.sub(r'(<pic:cNvPr\b[^>]*\bid=")[^"]+(")', replace_numeric_id, xml)

        def replace_hex_id(match):
            return f'{match.group(1)}="{self._next_native_hex_id()}"'

        xml = re.sub(
            r'\b(wp14:anchorId|wp14:editId|w14:paraId|w14:textId)="[^"]+"',
            replace_hex_id,
            xml
        )
        return xml

    def _copy_source_table(self, doc, ref, data, preserve_strict=False):
        cols = max((len(row) for row in data), default=0) if data else 0
        # Préservation native : on recopie aussi les tableaux complexes/larges.
        # Cela conserve les cellules fusionnées, couleurs, symboles, puces internes
        # et objets Word modifiables. On adapte ensuite seulement le contenant.
        src_doc = self._get_source_doc()
        if src_doc is None:
            return None
        try:
            ref = int(ref)
            if ref < 0 or ref >= len(src_doc.tables):
                return None
            src_table = src_doc.tables[ref]
            xml = src_table._tbl.xml

            # Ne pas injecter un tableau natif qui dépend des relations du
            # document source (images, formes avec r:id, objets liés, etc.).
            # Dans ce cas, on retombe sur la reconstruction sûre via data=.
            if self._xml_has_unsafe_relationships(xml):
                return None

            xml = self._sanitize_native_xml_ids(xml)
            new_tbl = parse_xml(xml)
            # Important : insérer avant le sectPr final, comme le fait python-docx,
            # sinon Word peut déplacer le tableau à la fin du document.
            doc._body._element.insert_element_before(new_tbl, 'w:sectPr')
            table = Table(new_tbl, doc._body)
            rows = len(data)
            self._trim_table_to_data_rows(table, rows)
            # Tableau natif Word : par défaut on conserve couleurs, fusions et
            # largeurs. En zone ANNEXES, copie strictement native : aucune police
            # ni bordure n'est modifiée.
            if not preserve_strict:
                self._set_existing_table_font_size(table, self.DEFAULT_FONT_SIZE)
                self._repair_missing_table_borders(table)
                self._allow_table_page_breaks(table)
            return table
        except Exception:
            return None

    # =====================================================
    # FORMATTING / FITTING
    # =====================================================

    def _continue_page_numbering(self, section):
        try:
            sectPr = section._sectPr
            for existing in sectPr.findall(qn('w:pgNumType')):
                sectPr.remove(existing)
            section.footer.is_linked_to_previous = True
        except Exception:
            pass

    def _font_size_for_table(self, rows, cols, data):
        """Police des tableaux reconstruits.

        Règle commune aux 4 types de documents : 11 pt par défaut.
        La réduction n'est utilisée qu'en dernier recours pour les tableaux
        vraiment larges ou très denses.
        """
        max_cell_len = max((len(str(cell)) for row in data for cell in row), default=0)
        avg_filled = 0
        try:
            filled = [len(str(cell)) for row in data for cell in row if str(cell).strip()]
            avg_filled = sum(filled) / len(filled) if filled else 0
        except Exception:
            avg_filled = 0

        if cols <= 4:
            return self.DEFAULT_FONT_SIZE
        if cols == 5 and max_cell_len < 70 and avg_filled < 24:
            return self.DEFAULT_FONT_SIZE
        if cols >= 8 and (max_cell_len >= 80 or avg_filled >= 32):
            return self.MIN_FONT_SIZE
        if cols >= 6 and (max_cell_len >= 50 or avg_filled >= 24):
            return self.COMPACT_FONT_SIZE
        return self.DEFAULT_FONT_SIZE

    def _prepare_table_layout(self, table, remove_fixed_grid=False):
        try:
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = True
        except Exception:
            pass
        self._set_table_width_percent(table, 100)
        self._set_table_cell_margins(table, top=30, start=35, bottom=30, end=35)
        if remove_fixed_grid:
            self._remove_fixed_widths(table)

    def _fill_table(self, table, data, font_size):
        for i, row in enumerate(data):
            for j in range(len(table.rows[i].cells)):
                cell = table.rows[i].cells[j]
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                value = self._restore_cell_breaks(row[j] if j < len(row) else "")
                cell.text = str(value).strip()

                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
                    paragraph.paragraph_format.first_line_indent = Pt(0)
                    paragraph.paragraph_format.left_indent = Pt(0)
                    paragraph.paragraph_format.right_indent = Pt(0)
                    paragraph.paragraph_format.space_before = Pt(0)
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.line_spacing = 1.0
                    paragraph.paragraph_format.keep_together = False
                    paragraph.paragraph_format.widow_control = True

                    for run in paragraph.runs:
                        # Préserver les couleurs, gras/italique et polices symboles des tableaux source.
                        txt = str(run.text or "")
                        if re.search(r"[A-Za-zÀ-ÿ0-9]", txt):
                            run.font.name = "Times New Roman"
                        run.font.size = Pt(font_size)
                        if i == 0 and font_size <= self.MIN_FONT_SIZE:
                            run.font.bold = True
                        if i == 0:
                            run.font.bold = True


    def _set_existing_table_font_size(self, table, font_size):
        """Harmonise uniquement la police d'un tableau natif.

        Ne modifie pas les bordures, couleurs, trames, largeurs ni fusions de
        cellules. Cette méthode corrige le bug des tableaux importés en 10 pt
        tout en gardant leur apparence Word source.
        """
        try:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            if not str(run.text or "").strip():
                                continue
                            if re.search(r"[A-Za-zÀ-ÿ0-9]", str(run.text or "")):
                                run.font.name = "Times New Roman"
                            run.font.size = Pt(font_size)
        except Exception:
            pass


    def _ensure_border_node(self, borders, name, val="single", size="4", color="auto"):
        node = borders.find(qn(f'w:{name}'))
        if node is None:
            node = OxmlElement(f'w:{name}')
            borders.append(node)
        current_val = node.get(qn('w:val'))
        # On répare seulement les bordures absentes ou explicitement désactivées.
        if current_val in (None, '', 'none', 'nil'):
            node.set(qn('w:val'), val)
            node.set(qn('w:sz'), size)
            node.set(qn('w:space'), '0')
            node.set(qn('w:color'), color)
        return node

    def _repair_missing_table_borders(self, table):
        """Sécurise les tableaux dont les bordures dépendaient d'un style Word.

        Certains tableaux gris arrivent avec des traits interrompus parce que la
        bordure était portée par le style du document source et non directement
        par les cellules. On ajoute uniquement les bordures manquantes/none,
        sans toucher aux couleurs de fond, au contenu, aux fusions ou aux
        bordures déjà définies.
        """
        try:
            tblPr = table._tbl.tblPr
            if tblPr is None:
                tblPr = OxmlElement('w:tblPr')
                table._tbl.insert(0, tblPr)
            tblBorders = tblPr.find(qn('w:tblBorders'))
            if tblBorders is None:
                tblBorders = OxmlElement('w:tblBorders')
                tblPr.append(tblBorders)
            for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
                self._ensure_border_node(tblBorders, side)

            for row in table.rows:
                for cell in row.cells:
                    tcPr = cell._tc.get_or_add_tcPr()
                    tcBorders = tcPr.find(qn('w:tcBorders'))
                    if tcBorders is None:
                        tcBorders = OxmlElement('w:tcBorders')
                        tcPr.append(tcBorders)
                    for side in ('top', 'left', 'bottom', 'right'):
                        self._ensure_border_node(tcBorders, side)
        except Exception:
            pass

    def _normalize_existing_table(self, table, font_size):
        for row_idx, row in enumerate(table.rows):
            for cell in row.cells:
                try:
                    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                except Exception:
                    pass
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.first_line_indent = Pt(0)
                    paragraph.paragraph_format.left_indent = Pt(0)
                    paragraph.paragraph_format.right_indent = Pt(0)
                    paragraph.paragraph_format.space_before = Pt(0)
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.line_spacing = 1.0
                    paragraph.paragraph_format.keep_together = False
                    paragraph.paragraph_format.widow_control = True
                    for run in paragraph.runs:
                        # Préserver les couleurs, gras/italique et polices symboles des tableaux source.
                        txt = str(run.text or "")
                        if re.search(r"[A-Za-zÀ-ÿ0-9]", txt):
                            run.font.name = "Times New Roman"
                        run.font.size = Pt(font_size)
                        if row_idx == 0 and font_size <= self.MIN_FONT_SIZE:
                            run.font.bold = True

    def _column_weights_from_data(self, data, cols):
        """Calcule des poids de colonnes selon le contenu.

        Colonnes vides / très courtes : petites. Colonnes texte : plus larges.
        On ne supprime jamais de colonne, on évite seulement qu'une colonne vide
        occupe autant d'espace qu'une colonne écrite.
        """
        weights = []
        for j in range(cols):
            values = []
            for row in data or []:
                val = str(row[j] if j < len(row) else "").strip()
                values.append(val)
            nonempty = [v for v in values if v]
            if not nonempty:
                weights.append(0.45)
                continue
            avg_len = sum(len(v) for v in nonempty) / max(len(nonempty), 1)
            max_len = max(len(v) for v in nonempty)
            fill_ratio = len(nonempty) / max(len(values), 1)
            if max_len <= 3 and fill_ratio <= 0.55:
                weights.append(0.55)
            elif max_len <= 6:
                weights.append(0.75)
            elif avg_len >= 28 or max_len >= 45:
                weights.append(2.4)
            elif avg_len >= 16 or max_len >= 30:
                weights.append(1.7)
            else:
                weights.append(1.0)
        total = sum(weights) or 1.0
        return [w / total for w in weights]

    def _apply_relative_column_widths(self, table, data, total_width_cm=None):
        try:
            cols = max(len(row) for row in data) if data else len(table.columns)
            if cols <= 1:
                return
            if total_width_cm is None:
                # Largeur utile portrait approximative avec marges académiques.
                # Même quand le document est temporairement en paysage, ce choix
                # reste sûr et évite les dépassements hors page.
                total_width_cm = 16.0
            weights = self._column_weights_from_data(data, cols)
            widths_twips = [max(360, int(total_width_cm * 567 * w)) for w in weights]

            tbl = table._tbl
            for grid in tbl.findall(qn('w:tblGrid')):
                tbl.remove(grid)
            grid = OxmlElement('w:tblGrid')
            for w in widths_twips:
                gc = OxmlElement('w:gridCol')
                gc.set(qn('w:w'), str(w))
                grid.append(gc)
            tbl.insert(0, grid)

            for row in table.rows:
                for j, cell in enumerate(row.cells):
                    if j >= len(widths_twips):
                        continue
                    tcPr = cell._tc.get_or_add_tcPr()
                    tcW = tcPr.find(qn('w:tcW'))
                    if tcW is None:
                        tcW = OxmlElement('w:tcW')
                        tcPr.append(tcW)
                    tcW.set(qn('w:type'), 'dxa')
                    tcW.set(qn('w:w'), str(widths_twips[j]))
        except Exception:
            pass

    def _set_table_width_percent(self, table, pct=100):
        try:
            tblPr = table._tbl.tblPr
            tblW = tblPr.find(qn('w:tblW'))
            if tblW is None:
                tblW = OxmlElement('w:tblW')
                tblPr.append(tblW)
            tblW.set(qn('w:type'), 'pct')
            tblW.set(qn('w:w'), str(int(pct * 50)))
        except Exception:
            pass

    def _set_table_cell_margins(self, table, top=30, start=35, bottom=30, end=35):
        try:
            tblPr = table._tbl.tblPr
            tblCellMar = tblPr.find(qn('w:tblCellMar'))
            if tblCellMar is None:
                tblCellMar = OxmlElement('w:tblCellMar')
                tblPr.append(tblCellMar)

            for m_name, m_value in {
                'top': top,
                'start': start,
                'left': start,
                'bottom': bottom,
                'end': end,
                'right': end,
            }.items():
                node = tblCellMar.find(qn(f'w:{m_name}'))
                if node is None:
                    node = OxmlElement(f'w:{m_name}')
                    tblCellMar.append(node)
                node.set(qn('w:w'), str(m_value))
                node.set(qn('w:type'), 'dxa')
        except Exception:
            pass

    def _remove_fixed_widths(self, table):
        try:
            tbl = table._tbl
            for tbl_grid in tbl.findall(qn('w:tblGrid')):
                tbl.remove(tbl_grid)
            for tc in tbl.iter(qn('w:tc')):
                tcPr = tc.find(qn('w:tcPr'))
                if tcPr is None:
                    continue
                for tcW in tcPr.findall(qn('w:tcW')):
                    tcPr.remove(tcW)
        except Exception:
            pass

    def _allow_table_page_breaks(self, table):
        try:
            for row in table.rows:
                trPr = row._tr.get_or_add_trPr()
                cant_split = trPr.find(qn('w:cantSplit'))
                if cant_split is not None:
                    trPr.remove(cant_split)
                for cell in row.cells:
                    for p in cell.paragraphs:
                        p.paragraph_format.keep_together = False
                        p.paragraph_format.widow_control = True
        except Exception:
            pass

    # =====================================================
    # PARSING
    # =====================================================

    def _restore_cell_breaks(self, value):
        value = str(value or "").strip()
        # Marqueurs produits par structural_parser._table_cell_to_text.
        value = re.sub(r"\s*(?:<br>|<BR>|⏎|↵)\s*", "\n", value)
        return value.strip()

    def _parse_ref(self, text):
        if not text:
            return None
        match = re.search(r"^ref=(\d+)\s*$", text, re.MULTILINE)
        if match:
            return int(match.group(1))
        return None

    def _looks_like_non_table_line(self, clean):
        """Stoppe la reconstruction avant les paragraphes qui ne font pas partie du tableau.

        Les lignes Source/Figure/Titre qui suivent un tableau dans le document source
        ne doivent jamais devenir des lignes de tableau reconstruit.
        """
        if not clean:
            return True
        low = clean.lower().strip()
        if low.startswith(("caption=", "source=", "src=", "ref=", "[image]", "[figure]", "[table]", "[h1]", "[h2]", "[h3]")):
            return True
        if re.match(r"^source\s*[:：]", clean, re.I):
            return True
        if re.match(r"^(figure|fig\.|image|photo|sch[ée]ma)\s*\d*\s*[:.\-–—]", clean, re.I):
            return True
        if re.match(r"^(tableau|table)\s*\d+\s*[:.\-–—]", clean, re.I):
            return True
        if re.match(r"^chapitre\s+[ivxlcdm\d]+\b", clean, re.I):
            return True
        return False

    def _norm_key(self, text):
        text = str(text or "")
        text = unicodedata.normalize("NFD", text)
        text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
        return re.sub(r"\s+", " ", text).strip().upper()

    def _line_has_pair_headers(self, line, left, right):
        key = self._norm_key(line)
        return left in key and right in key

    def _bullet_items_from_line(self, line):
        clean = str(line or "").strip()
        if not clean:
            return []
        tokens = [t.strip() for t in re.split(r"\t+", clean) if t.strip()]
        items = []
        i = 0
        bullet_re = r"^[•\-–—▪▸◆→✓✔☐○‣⁃]$"
        while i < len(tokens):
            tok = tokens[i]
            if re.match(bullet_re, tok) and i + 1 < len(tokens):
                items.append("- " + tokens[i + 1].strip())
                i += 2
            elif re.match(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", tok):
                items.append("- " + re.sub(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", tok).strip())
                i += 1
            else:
                # Cas collé avec espaces : - élément    - élément
                m = re.match(r"^[-•]\s*(.+?)\s{2,}[-•]\s*(.+)$", tok)
                if m:
                    items.extend(["- " + m.group(1).strip(), "- " + m.group(2).strip()])
                elif tok:
                    items.append(tok)
                i += 1
        return [it for it in items if it.strip()]

    def _clean_matrix_item(self, value):
        value = self._restore_cell_breaks(value)
        value = re.sub(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", value).strip()
        return value

    def _split_matrix_line_cells(self, line):
        line = self._restore_cell_breaks(line)
        if "|" in line:
            return [self._clean_matrix_item(c) for c in line.split("|")]
        if "\t" in line:
            return [self._clean_matrix_item(c) for c in line.split("\t")]
        return [self._clean_matrix_item(line)]

    def _collect_matrix_cell_items(self, lines):
        """Répartit les lignes d'une matrice 2 colonnes en cellules.

        Cas fréquent dans les rapports : la cellule gauche contient plusieurs
        paragraphes puis une ligne avec « gauche | droite » démarre la cellule
        droite. Les lignes suivantes sans séparateur appartiennent alors à la
        cellule droite. Cette logique évite de transformer une fenêtre SEPO en
        10 petites lignes ou en un seul en-tête.
        """
        left, right = [], []
        side = "left"
        for raw_line in lines:
            line = str(raw_line or "").strip()
            if not line:
                continue
            cells = [c for c in self._split_matrix_line_cells(line) if str(c or "").strip()]
            if not cells:
                continue
            if len(cells) >= 2:
                left.append(cells[0])
                right.extend(cells[1:])
                side = "right"
                continue
            if side == "right":
                right.append(cells[0])
            else:
                left.append(cells[0])
        return "\n".join(left).strip(), "\n".join(right).strip()

    def _parse_sepo_matrix_data(self, raw):
        """Reconstruit les matrices SEPO/SWOT à cellules multi-paragraphes.

        Ces tableaux ont visuellement 2 colonnes et 4 lignes, mais leur texte
        brut contient plusieurs puces par cellule. Le parser ligne-par-ligne
        les éclatait et pouvait sortir le contenu sous le tableau.
        """
        if not raw:
            return None
        safe_raw = re.split(r"\n\s*(?:source|caption|src|ref)\s*=", raw, maxsplit=1, flags=re.I)[0].strip()
        raw_lines = [ln.strip() for ln in safe_raw.splitlines() if ln.strip()]
        lines = []
        for ln in raw_lines:
            if re.match(r"^source\s*[:：]", ln, flags=re.I):
                break
            if self._looks_like_non_table_line(ln):
                break
            lines.append(ln)
        if len(lines) < 4:
            return None

        h1 = h2 = None
        for idx, line in enumerate(lines):
            if self._line_has_pair_headers(line, "SUCCES", "ECHECS") or self._line_has_pair_headers(line, "FORCES", "FAIBLESSES"):
                h1 = idx
            if self._line_has_pair_headers(line, "POTENTIALITES", "OBSTACLES") or self._line_has_pair_headers(line, "OPPORTUNITES", "MENACES"):
                h2 = idx
                break
        if h1 is None or h2 is None or h2 <= h1:
            return None

        header1 = [c.strip() for c in re.split(r"\t+|\s{2,}", lines[h1]) if c.strip()]
        header2 = [c.strip() for c in re.split(r"\t+|\s{2,}", lines[h2]) if c.strip()]
        if len(header1) < 2 or len(header2) < 2:
            return None

        left1, right1 = self._collect_matrix_cell_items(lines[h1 + 1:h2])
        left2, right2 = self._collect_matrix_cell_items(lines[h2 + 1:])

        if not any([left1, right1, left2, right2]):
            return None

        return [
            [header1[0], header1[1]],
            [left1, right1],
            [header2[0], header2[1]],
            [left2, right2],
        ]

    def _parse_data(self, text):
        if not text:
            return None

        match = re.search(r"^data=(.+)$", text, re.DOTALL | re.MULTILINE)
        if not match:
            return None

        raw = match.group(1).strip()
        special_data = self._parse_sepo_matrix_data(raw)
        if special_data:
            return special_data

        raw = re.split(r"\n\s*(?:source|caption|src|ref)\s*=", raw, maxsplit=1, flags=re.I)[0].strip()
        if not raw:
            return None

        lines = [ln.rstrip() for ln in raw.split("\n") if ln.strip()]
        data = []
        for line in lines:
            clean = line.strip()
            if self._looks_like_non_table_line(clean):
                break
            if "|" in clean:
                row = [self._restore_cell_breaks(c) for c in clean.split("|")]
            elif "\t" in clean:
                row = [self._restore_cell_breaks(c) for c in clean.split("\t")]
            else:
                row = [self._restore_cell_breaks(c) for c in re.split(r"\s{2,}", clean) if c.strip()]
                if len(row) <= 1:
                    row = [self._restore_cell_breaks(clean)]
            if any(cell for cell in row):
                data.append(row)

        if not data:
            return None

        max_cols = max(len(row) for row in data)
        data = [row + [""] * (max_cols - len(row)) for row in data]
        return data
