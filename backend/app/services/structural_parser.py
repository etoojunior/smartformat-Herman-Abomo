"""
Structural Parser — cœur du système SmartFormat.
Lit TOUS les objets Word sans jamais détruire la structure.
CORRIGÉ : tableaux exportés au format [TABLE]\ndata=... pour le moteur DOCX.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import re
import unicodedata

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


@dataclass
class DocumentBlock:
    block_type: str
    position: int
    text: str = ""
    raw_xml: Optional[object] = None
    word_style: str = ""
    is_bold: bool = False
    is_uppercase: bool = False
    is_centered: bool = False
    font_size: float = 0.0
    indent_level: int = 0
    spacing_before: float = 0.0
    spacing_after: float = 0.0
    heading_score: float = 0.0
    heading_level: int = 0
    charter_key: str = ""
    mapping_confidence: float = 0.0
    mapping_method: str = ""
    table_data: Optional[list] = None
    image_rels: Optional[list] = None


@dataclass
class DocumentModel:
    blocks: list = field(default_factory=list)
    doc_type: str = ""
    anomalies: list = field(default_factory=list)
    sections_missing: list = field(default_factory=list)
    original_file_path: str = ""
    sections: dict = field(default_factory=dict)
    full_text: str = ""
    cover_meta: dict = field(default_factory=dict)


def _is_numbered_heading(text: str) -> tuple:
    t = text.strip()
    if re.match(r'^CHAPITRE\s+[IVXivx\d]+', t, re.IGNORECASE):
        return True, 1
    m = re.match(r'^(\d+)(\.\d+)*\.?\s+\S', t)
    if m:
        dots = t[:t.index(' ')].count('.')
        return True, min(dots + 1, 6)
    if re.match(r'^[IVX]{1,4}[\.\s\-]', t, re.IGNORECASE):
        return True, 1
    return False, 0


def _compute_heading_score(text, word_style, is_bold, is_uppercase, is_centered, font_size, spacing_before):
    if not text or not text.strip():
        return 0.0, 0
    t = text.strip()
    length = len(t)
    if word_style:
        sl = word_style.lower()
        if 'heading 1' in sl or 'titre 1' in sl or 'heading1' in sl:
            return 10.0, 1
        if 'heading 2' in sl or 'titre 2' in sl or 'heading2' in sl:
            return 10.0, 2
        if 'heading 3' in sl or 'titre 3' in sl or 'heading3' in sl:
            return 10.0, 3
        if 'heading' in sl or 'titre' in sl:
            return 9.0, 1
    score = 0.0
    if is_uppercase or (length > 2 and t == t.upper() and not t.isdigit()):
        score += 2.5
    if is_bold:
        score += 2.0
    if is_centered:
        score += 1.0
    if font_size >= 14:
        score += 1.5
    elif font_size >= 13:
        score += 0.75
    if spacing_before >= 12:
        score += 0.75
    if length <= 80:
        score += 0.5
    if length > 200:
        score -= 2.0
    is_num, num_level = _is_numbered_heading(t)
    if is_num:
        score += 2.0
    score = min(max(score, 0.0), 10.0)
    level = 0
    if score >= 5.0:
        if is_num:
            level = num_level
        elif is_centered and (is_uppercase or font_size >= 14):
            level = 1
        elif is_uppercase:
            level = 1
        else:
            level = 2
    return score, level


def _extract_para_props(para) -> dict:
    props = {
        'text': para.text or '',
        'word_style': '',
        'is_bold': False,
        'is_uppercase': False,
        'is_centered': False,
        'font_size': 0.0,
        'indent_level': 0,
        'spacing_before': 0.0,
        'spacing_after': 0.0,
    }
    try:
        if para.style and para.style.name:
            props['word_style'] = para.style.name
    except Exception:
        pass
    try:
        if para.alignment == WD_ALIGN_PARAGRAPH.CENTER:
            props['is_centered'] = True
    except Exception:
        pass
    try:
        fmt = para.paragraph_format
        if fmt.space_before and fmt.space_before.pt:
            props['spacing_before'] = fmt.space_before.pt
        if fmt.space_after and fmt.space_after.pt:
            props['spacing_after'] = fmt.space_after.pt
        if fmt.left_indent and fmt.left_indent.pt:
            props['indent_level'] = int(fmt.left_indent.pt / 36)
    except Exception:
        pass
    run_bolds = []
    run_sizes = []
    try:
        for run in para.runs:
            if run.bold is not None:
                run_bolds.append(run.bold)
            if run.font and run.font.size:
                run_sizes.append(run.font.size.pt)
    except Exception:
        pass
    if run_bolds:
        props['is_bold'] = any(run_bolds)
    if run_sizes:
        props['font_size'] = max(run_sizes)
    if props['font_size'] == 0.0:
        try:
            if para.style and para.style.font and para.style.font.size:
                props['font_size'] = para.style.font.size.pt
        except Exception:
            pass
    t = props['text'].strip()
    if t and t == t.upper() and len(t) > 2 and not t.isdigit():
        props['is_uppercase'] = True
    return props


def _extract_table_data(table) -> list:
    """Extrait les données tableau. Déduplique les lignes fusionnées."""
    rows = []
    seen_rows = set()
    try:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cells.append(cell.text.strip().replace('\n', ' '))
            row_key = tuple(cells)
            if row_key not in seen_rows:
                rows.append(cells)
                seen_rows.add(row_key)
    except Exception:
        pass
    return rows


def _table_data_to_engine_format(table_data: list, caption: str = "") -> str:
    """
    CORRECTION CRITIQUE : convertit les données tableau au format attendu
    par TableManager._parse_data() :
        [TABLE]
        caption=...
        data=col1|col2|col3
        val1|val2|val3
    Sans ce format, les tableaux apparaissent comme texte brut.
    """
    if not table_data:
        return ""
    lines = ["[TABLE]"]
    if caption:
        lines.append(f"caption={caption}")
    if table_data:
        first_row = " | ".join(str(c) for c in table_data[0])
        lines.append(f"data={first_row}")
        for row in table_data[1:]:
            lines.append(" | ".join(str(c) for c in row))
    return "\n".join(lines)


def _table_to_readable_text(table_data: list) -> str:
    """Format lisible pour l'IA (extraction meta, full_text)."""
    lines = []
    for row in table_data:
        lines.append(' | '.join(str(c) for c in row))
    return '\n'.join(lines)


def parse_document(file_path: str) -> DocumentModel:
    """
    Parse un document DOCX et retourne un DocumentModel riche.
    NE DÉTRUIT JAMAIS le contenu original.
    PRÉSERVE : paragraphes, tableaux (format moteur), images, styles.
    """
    model = DocumentModel(original_file_path=file_path)
    try:
        doc = Document(file_path)
    except Exception as e:
        model.anomalies.append(f"Impossible d'ouvrir le fichier: {e}")
        return model

    blocks = []
    text_parts = []
    position = 0
    body = doc.element.body
    table_index = {id(t._element): t for t in doc.tables}

    for element in body:
        tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag

        if tag == 'p':
            para_obj = None
            try:
                for p in doc.paragraphs:
                    if p._element is element:
                        para_obj = p
                        break
            except Exception:
                pass

            if para_obj is None:
                text = ''.join(node.text or '' for node in element.iter(qn('w:t')))
                if text.strip():
                    block = DocumentBlock(block_type='paragraph', position=position, text=text, raw_xml=element)
                    blocks.append(block)
                    text_parts.append(text)
                    position += 1
                continue

            props = _extract_para_props(para_obj)
            text = props['text']
            if not text.strip():
                position += 1
                continue

            score, level = _compute_heading_score(
                text, props['word_style'], props['is_bold'],
                props['is_uppercase'], props['is_centered'],
                props['font_size'], props['spacing_before'],
            )

            block = DocumentBlock(
                block_type='paragraph', position=position, text=text,
                raw_xml=element, word_style=props['word_style'],
                is_bold=props['is_bold'], is_uppercase=props['is_uppercase'],
                is_centered=props['is_centered'], font_size=props['font_size'],
                indent_level=props['indent_level'],
                spacing_before=props['spacing_before'],
                spacing_after=props['spacing_after'],
                heading_score=score, heading_level=level,
            )
            blocks.append(block)
            text_parts.append(text)

        elif tag == 'tbl':
            table_obj = table_index.get(id(element))
            table_data = _extract_table_data(table_obj) if table_obj else []

            # Format moteur DOCX : [TABLE]\ndata=...
            engine_text = _table_data_to_engine_format(table_data)
            # Format lisible pour full_text / IA
            readable_text = _table_to_readable_text(table_data)

            block = DocumentBlock(
                block_type='table',
                position=position,
                text=engine_text,
                raw_xml=element,
                table_data=table_data,
            )
            blocks.append(block)
            if readable_text.strip():
                text_parts.append(f"[TABLEAU]\n{readable_text}")

        position += 1

    model.blocks = blocks
    model.full_text = '\n'.join(text_parts)
    return model


def extract_sections_from_model(model: DocumentModel, expected_keys: list, min_heading_score: float = 4.5) -> dict:
    """
    Extrait les sections du DocumentModel — non-destructif.
    PRÉSERVE les tableaux (format [TABLE]\ndata=...) dans chaque section.
    """
    from app.services.section_normalizer import normalize_key

    blocks = model.blocks
    if not blocks:
        return {}

    heading_blocks = [
        b for b in blocks
        if b.heading_score >= min_heading_score and b.block_type == 'paragraph'
    ]

    if not heading_blocks:
        # Fallback : tout le contenu sous "introduction"
        content_parts = []
        for b in blocks:
            if b.text.strip():
                content_parts.append(b.text)
        return {'introduction': '\n\n'.join(content_parts)}

    sections_raw = {}

    for i, h_block in enumerate(heading_blocks):
        title = h_block.text.strip()
        charter_key = normalize_key(title)

        start_pos = h_block.position + 1
        end_pos = (
            heading_blocks[i + 1].position
            if i + 1 < len(heading_blocks)
            else len(blocks)
        )

        content_blocks = [b for b in blocks if start_pos <= b.position < end_pos]

        content_parts = []
        for cb in content_blocks:
            if not cb.text.strip():
                continue
            # Tableaux : déjà au format [TABLE]\ndata=... (format moteur)
            content_parts.append(cb.text)

        sections_raw[charter_key] = '\n\n'.join(content_parts)

    for key in expected_keys:
        if key not in sections_raw:
            sections_raw[key] = ''

    return sections_raw


def extract_full_text(file_path: str) -> str:
    """Extrait le texte complet d'un DOCX (paragraphes + tableaux lisibles)."""
    model = parse_document(file_path)
    return model.full_text
