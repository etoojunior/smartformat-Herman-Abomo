"""
Structural Parser — cœur du système SmartFormat.

Lit TOUS les objets Word (paragraphes, tableaux, images, styles)
sans jamais détruire la structure documentaire originale.
Produit un DocumentModel riche avec multi-signal heading detection.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import os
import re
import unicodedata
import zipfile
import base64
from pathlib import Path
from lxml import etree


from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


# =========================================================
# DATACLASSES
# =========================================================

@dataclass
class DocumentBlock:
    """Représente un bloc élémentaire du document Word."""

    block_type: str           # 'paragraph' | 'table' | 'image'
    position: int             # index dans le corps du doc

    # Contenu textuel
    text: str = ""
    formatted_text: str = ""
    raw_xml: Optional[object] = None  # element lxml

    # Propriétés Word
    word_style: str = ""
    is_bold: bool = False
    is_uppercase: bool = False
    is_centered: bool = False
    font_size: float = 0.0
    indent_level: int = 0
    spacing_before: float = 0.0
    spacing_after: float = 0.0

    # Score de titre (0–10)
    heading_score: float = 0.0
    heading_level: int = 0        # 1-6 si titre détecté, 0 sinon

    # Mapping charte
    charter_key: str = ""
    mapping_confidence: float = 0.0
    mapping_method: str = ""      # 'style' | 'score' | 'pattern' | 'ai'

    # Données structurées (tableaux)
    table_data: Optional[list] = None
    table_index: Optional[int] = None
    image_rels: Optional[list] = None
    image_path: Optional[str] = None
    image_width_cm: float = 0.0   # taille affichée dans le Word source, si disponible
    image_height_cm: float = 0.0
    page_orientation: str = "portrait"  # portrait | landscape, hérité de la section Word source


@dataclass
class DocumentModel:
    """Modèle documentaire complet préservant toute la structure."""

    blocks: list = field(default_factory=list)
    doc_type: str = ""
    anomalies: list = field(default_factory=list)
    sections_missing: list = field(default_factory=list)
    original_file_path: str = ""

    # Sections détectées (clé charte → blocs)
    sections: dict = field(default_factory=dict)

    # Texte complet (pour compatibilité IA)
    full_text: str = ""

    # Métadonnées couverture extraites
    cover_meta: dict = field(default_factory=dict)




# =========================================================
# PROTECTION DES LIGNES TECHNIQUES
# =========================================================

def _line_is_technical_or_data(text: str) -> bool:
    """Empêche les tableaux de valeurs, pseudo-code et formules de devenir des titres."""
    t = str(text or "").strip()
    if not t:
        return False

    # Tableaux/listes de valeurs : [8, 3, 1] ou [0, 1, 2]
    if re.match(r"^\[[\d\s,;:.\-+]+\]$", t):
        return True

    # Lignes contenant beaucoup de symboles techniques.
    if any(sym in t for sym in ("←", "→", "<=", ">=", "==", "!=", ":=", "[", "]", "{", "}")):
        # Une vraie ligne de titre peut contenir une parenthèse, mais rarement ces symboles.
        return True

    # Appel de fonction / pseudo-code : QUICKSORT(T, début, fin)
    if re.match(r"^[A-Z_][A-Z0-9_]*\s*\([^)]*\)\s*$", t):
        return True

    # Affectations techniques.
    if re.match(r"^\w+\s*(?:=|←|:=)\s*.+", t):
        return True

    # Étapes d'exécution : à garder comme contenu, pas comme titre automatique.
    if re.match(r"^Étape\s+\d+\b", t, re.I):
        return True

    return False


# =========================================================
# SIGNALS DE DÉTECTION MULTI-CRITÈRES
# =========================================================

def _is_numbered_heading(text: str) -> tuple[bool, int]:
    """
    Détecte les titres numérotés sans confondre les mots
    qui commencent par I/V/X avec des chiffres romains.
    """
    t = text.strip()

    if re.match(r'^CHAPITRE\s+[IVXLCDMivxlcdm\d]+\b', t, re.IGNORECASE):
        return True, 1

    # 1. Titre / 1.1 Titre / 1.1.1 Titre
    m = re.match(r'^(\d+)(\.\d+)*\.?\s+\S', t)
    if m:
        prefix = re.match(r'^[\d.]+', t).group(0)
        dots = prefix.strip('.').count('.')
        return True, min(dots + 1, 6)

    # I. Titre / II - Titre / IV Titre : le séparateur est obligatoire
    if re.match(r'^[IVXLCDMivxlcdm]{1,8}(?:\.|\-|\))\s+\S', t):
        return True, 1

    # I TITRE en majuscules courtes, fréquent dans les exposés
    if re.match(r'^[IVXLCDMivxlcdm]{1,8}\s+[A-ZÉÈÀÂÊÎÔÛÇ][A-ZÉÈÀÂÊÎÔÛÇ\s\-]{3,}$', t):
        return True, 1

    return False, 0

def _compute_heading_score(
    text: str,
    word_style: str,
    is_bold: bool,
    is_uppercase: bool,
    is_centered: bool,
    font_size: float,
    spacing_before: float,
) -> tuple[float, int]:
    """
    Calcule un score de titre (0–10) et le niveau estimé.
    Combine plusieurs signaux sans dépendre d'un seul.
    """

    if not text or not text.strip():
        return 0.0, 0

    t = text.strip()
    if _line_is_technical_or_data(t):
        return 0.0, 0
    length = len(t)

    # ── Signal 0 : style Word explicite (le plus fiable) ──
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

    # ── Signal 1 : majuscules ──
    if is_uppercase or (length > 2 and t == t.upper() and not t.isdigit()):
        score += 2.5

    # ── Signal 2 : gras ──
    if is_bold:
        score += 2.0

    # ── Signal 3 : centré ──
    if is_centered:
        score += 1.0

    # ── Signal 4 : grande police ──
    if font_size >= 14:
        score += 1.5
    elif font_size >= 13:
        score += 0.75

    # ── Signal 5 : espacement avant important ──
    if spacing_before >= 12:
        score += 0.75

    # ── Signal 6 : longueur courte (les titres sont courts) ──
    if length <= 80:
        score += 0.5
    if length > 200:
        score -= 2.0

    # ── Signal 7 : numérotation documentaire ──
    is_num, num_level = _is_numbered_heading(t)
    if is_num:
        score += 2.0

    # Score final plafonné
    score = min(score, 10.0)
    score = max(score, 0.0)

    # Niveau estimé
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


# =========================================================
# EXTRACTION DES PROPRIÉTÉS D'UN PARAGRAPHE
# =========================================================

def _extract_para_props(para) -> dict:
    """
    Lit les vraies propriétés Word d'un paragraphe python-docx.
    """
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

    # Style Word
    try:
        if para.style and para.style.name:
            props['word_style'] = para.style.name
    except Exception:
        pass

    # Alignement
    try:
        if para.alignment in (
            WD_ALIGN_PARAGRAPH.CENTER,
        ):
            props['is_centered'] = True
    except Exception:
        pass

    # Espacement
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

    # Propriétés des runs (gras, taille police)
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

    # Fallback : taille depuis le style
    if props['font_size'] == 0.0:
        try:
            if para.style and para.style.font and para.style.font.size:
                props['font_size'] = para.style.font.size.pt
        except Exception:
            pass

    # Majuscules
    t = props['text'].strip()
    if t and t == t.upper() and len(t) > 2 and not t.isdigit():
        props['is_uppercase'] = True

    return props


def _paragraph_has_word_numbering(para) -> bool:
    """Vrai si Word encode le paragraphe comme liste/puce/numérotation.

    Dans beaucoup de DOCX, le symbole de puce n'est pas présent dans para.text ;
    il existe seulement dans w:numPr. On normalise alors vers une puce simple
    (•), tout en conservant le texte réel.
    """
    try:
        pPr = para._p.pPr
        if pPr is not None and pPr.numPr is not None:
            return True
    except Exception:
        pass
    try:
        style_name = para.style.name.lower() if para.style and para.style.name else ""
        if any(k in style_name for k in ("list", "liste", "puce", "bullet", "number")):
            return True
    except Exception:
        pass
    return False



def _paragraph_numbering_info(para):
    """Retourne (numId, ilvl, numFmt) si le paragraphe Word est numéroté.

    Sert à distinguer les vraies puces des énumérations décimales encodées par
    Word. Sans cela, python-docx donne parfois seulement le texte, et l'ancien
    code transformait toutes les listes Word en puces.
    """
    try:
        pPr = para._p.pPr
        if pPr is None or pPr.numPr is None:
            return None
        numPr = pPr.numPr
        numId = str(numPr.numId.val) if numPr.numId is not None else ""
        ilvl = str(numPr.ilvl.val) if numPr.ilvl is not None else "0"
        if not numId:
            return None
        numbering = para.part.numbering_part.element
        abs_id = None
        for num in numbering.findall(qn('w:num')):
            if num.get(qn('w:numId')) == numId:
                abs_node = num.find(qn('w:abstractNumId'))
                if abs_node is not None:
                    abs_id = abs_node.get(qn('w:val'))
                break
        num_fmt = "bullet"
        if abs_id is not None:
            for abstract in numbering.findall(qn('w:abstractNum')):
                if abstract.get(qn('w:abstractNumId')) != abs_id:
                    continue
                for lvl in abstract.findall(qn('w:lvl')):
                    if lvl.get(qn('w:ilvl')) == ilvl:
                        fmt_node = lvl.find(qn('w:numFmt'))
                        if fmt_node is not None and fmt_node.get(qn('w:val')):
                            num_fmt = fmt_node.get(qn('w:val'))
                        break
                break
        return numId, int(ilvl or 0), str(num_fmt or "bullet")
    except Exception:
        return None


def _format_numbering_prefix(fmt, count):
    fmt = str(fmt or "").lower()
    if fmt == "bullet":
        return "• "
    if fmt in {"decimal", "decimalzero", "ordinal"}:
        return f"{count}. "
    if fmt in {"lowerletter", "lowerletter"}:
        return f"{chr(96 + ((count - 1) % 26) + 1)}. "
    if fmt in {"upperletter"}:
        return f"{chr(64 + ((count - 1) % 26) + 1)}. "
    # Pour les formats trop spécifiques, on garde une puce stable.
    return "• "

def _run_effective_bold(run) -> bool:
    try:
        if run.bold is not None:
            return bool(run.bold)
    except Exception:
        pass
    try:
        if run.style and run.style.font and run.style.font.bold is not None:
            return bool(run.style.font.bold)
    except Exception:
        pass
    return False


def _plain_marker_candidate(text: str) -> str:
    t = str(text or "").strip().replace("\u00a0", " ")
    t = re.sub(r"^\s*[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", t)
    t = t.replace("**", "").replace("__", "")
    t = re.sub(r"^\s*\*\s*", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _is_document_marker_line(text: str) -> bool:
    clean = _plain_marker_candidate(text)
    return bool(
        re.match(r"^Source\s*[:：]\s*\S", clean, re.I)
        or re.match(r"^(Tableau|Table)\s*\d+\s*[:.\-–—]\s*\S", clean, re.I)
        or re.match(r"^(Figure|Fig\.|Image|Photo|Sch[ée]ma)\s*\d+\s*[:.\-–—]\s*\S", clean, re.I)
    )


def _extract_formatted_para_text(para, plain_text: str, numbering_prefix: str = "") -> str:
    """Retourne le texte avec balises **gras** internes + puce Word normalisée.

    Le texte brut reste utilisé pour détecter les titres ; cette version sert
    seulement à reconstruire le contenu normal afin de ne pas perdre les parties
    en gras à l'intérieur des paragraphes/listes.
    """
    plain_text = str(plain_text or "")
    parts = []
    try:
        for run in para.runs:
            value = run.text or ""
            if not value:
                continue
            if _run_effective_bold(run):
                parts.append(f"**{value}**")
            else:
                parts.append(value)
    except Exception:
        parts = []

    formatted = "".join(parts).strip() or plain_text.strip()

    # Les textes dans les hyperliens Word ne sont pas toujours exposés dans
    # para.runs par python-docx. Dans ce cas, paragraph.text contient bien
    # l'URL, mais la reconstruction run par run la perdait. C'était visible
    # dans les bibliographies : "Lien : https://..." devenait seulement
    # "Lien :". Correction volontairement ciblée : si le paragraphe brut
    # contient une URL et que la version formatée ne la contient plus, on garde
    # le texte brut complet pour ne jamais supprimer le lien utilisateur.
    if re.search(r"(?:https?://|www\.)", plain_text, re.I) and not re.search(r"(?:https?://|www\.)", formatted, re.I):
        formatted = plain_text.strip()

    # Les marqueurs documentaires doivent rester bruts pour être reconnus ensuite.
    if _is_document_marker_line(plain_text):
        return _plain_marker_candidate(plain_text)

    # Évite les marqueurs gras imbriqués/vides trop fréquents après certains copier-coller.
    formatted = re.sub(r"\*\*\s*\*\*", "", formatted)
    formatted = re.sub(r"\*\*(\s+)\*\*", r"\1", formatted)

    if _paragraph_has_word_numbering(para):
        visible = formatted.lstrip()
        # Ne pas préfixer si l'utilisateur avait déjà un symbole/numéro visible.
        if not re.match(r"^([•\-–—*▪▸◆→✓✔☐○‣⁃]|\d+[\.)]|[a-zA-Z][\.)])\s+", visible):
            formatted = (numbering_prefix or "• ") + visible
    return formatted


# =========================================================
# EXTRACTION D'UN TABLEAU
# =========================================================

def _extract_table_data(table) -> list:
    """
    Retourne les données du tableau sous forme de liste de lignes.
    Chaque ligne est une liste de cellules texte.
    """
    rows = []
    try:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cells.append(cell.text.strip())
            rows.append(cells)
    except Exception:
        pass
    return rows


def _table_cell_to_text(cell) -> str:
    """Sérialise une cellule sans casser les lignes du tableau.

    Avant, les retours à la ligne internes d'une cellule Word étaient injectés
    tels quels dans data=. Le body_builder les lisait alors comme de nouvelles
    lignes de tableau, ce qui cassait les tableaux complexes : SEPO, matrices,
    planifications avec tâches sur plusieurs lignes, cellules à puces, etc.

    On encode donc les retours internes avec un marqueur réversible. Le rendu
    DOCX les restaure ensuite dans la cellule.
    """
    value = str(cell or "").strip()
    value = value.replace('\r\n', '\n').replace('\r', '\n')
    value = re.sub(r"\n+", " <br> ", value)
    value = value.replace('|', '/')
    return re.sub(r"\s+", " ", value).strip()


def _table_to_text(table_data: list) -> str:
    """Convertit les données tableau en texte tabulé robuste."""
    lines = []
    for row in table_data:
        lines.append(' | '.join(_table_cell_to_text(cell) for cell in row))
    return '\n'.join(lines)



# =========================================================
# IMAGES DOCX
# =========================================================

def _extract_image_rids_from_paragraph(element) -> list:
    """Retourne les rId des images ancrées dans un paragraphe.

    Couvre les images modernes a:blip et certains anciens objets VML
    v:imagedata, fréquents dans des schémas/cartes collés depuis Word.
    """
    rids = []
    rel_attrs = (
        '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed',
        '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}link',
        '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id',
        '{urn:schemas-microsoft-com:office:office}relid',
    )
    try:
        for node in element.iter():
            tag = str(node.tag).lower()
            if tag.endswith('}blip') or tag.endswith('}imagedata'):
                rid = None
                for attr in rel_attrs:
                    rid = node.get(attr)
                    if rid:
                        break
                if rid and rid not in rids:
                    rids.append(rid)
    except Exception:
        pass
    return rids


def _extract_image_extents_cm_from_paragraph(element) -> list[tuple[float, float]]:
    """Retourne les tailles d'affichage Word des images du paragraphe en cm.

    Word stocke la taille affichée dans wp:extent (cx/cy en EMU). Cette valeur
    est plus fiable que la résolution en pixels pour conserver la taille réelle
    de la figure insérée par l'utilisateur.
    """
    out = []
    try:
        for node in element.iter():
            tag = str(node.tag).lower()
            if tag.endswith('}extent'):
                cx = node.get('cx')
                cy = node.get('cy')
                if cx and cy:
                    w = round(int(cx) / 360000, 3)
                    h = round(int(cy) / 360000, 3)
                    if w > 0 and h > 0:
                        out.append((w, h))
    except Exception:
        pass
    return out



def _paragraph_has_large_native_object(element) -> bool:
    """Détecte les dessins/formes Word complexes non image.

    Ces blocs (organigrammes, arbres à problèmes/objectifs, formes avec flèches)
    doivent rester éditables : on les copie donc comme OOXML natif plutôt que
    comme capture image ou texte reconstruit.
    """
    try:
        has_blip = bool(_extract_image_rids_from_paragraph(element))
        if has_blip:
            return False
        xml = element.xml if hasattr(element, 'xml') else ''
        if len(xml) < 25000:
            return False
        count = 0
        for node in element.iter():
            tag = str(node.tag).lower()
            if any(tag.endswith(x) for x in ('}shape', '}group', '}sp', '}cxnsp', '}drawing', '}pict')):
                count += 1
                if count >= 8:
                    return True
    except Exception:
        pass
    return False


def _serialize_native_object(element) -> str:
    try:
        return base64.b64encode(etree.tostring(element)).decode('ascii')
    except Exception:
        return ''


def _save_related_image(doc, rid: str, file_path: str, position: int, index: int) -> str:
    """Sauvegarde une image Word liée par rId et retourne son chemin local."""
    try:
        part = doc.part.related_parts.get(rid)
        if not part:
            return ""

        ext = Path(str(part.partname)).suffix or ".png"
        base = Path(file_path).stem.replace(' ', '_')
        out_dir = Path("uploads") / "_extracted_images" / base
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"image_{position}_{index}{ext}"
        out_path.write_bytes(part.blob)
        return str(out_path)
    except Exception:
        return ""


# =========================================================
# ORIENTATION SOURCE PAR BLOC
# =========================================================

def _sectpr_orientation(sect_pr) -> str:
    """Retourne l'orientation d'un w:sectPr Word."""
    try:
        pg_sz = sect_pr.find(qn('w:pgSz'))
        if pg_sz is not None:
            orient = (pg_sz.get(qn('w:orient')) or '').lower()
            if orient == 'landscape':
                return 'landscape'
            w = int(pg_sz.get(qn('w:w')) or 0)
            h = int(pg_sz.get(qn('w:h')) or 0)
            if w and h and w > h:
                return 'landscape'
    except Exception:
        pass
    return 'portrait'


def _element_sectpr(element):
    """Trouve un w:sectPr attaché à un paragraphe ou au body."""
    try:
        if element.tag == qn('w:p'):
            p_pr = element.find(qn('w:pPr'))
            if p_pr is not None:
                sect_pr = p_pr.find(qn('w:sectPr'))
                if sect_pr is not None:
                    return sect_pr
        if element.tag == qn('w:sectPr'):
            return element
    except Exception:
        pass
    return None


def _body_orientation_by_index(body) -> dict[int, str]:
    """Approxime l'orientation source de chaque bloc du body.

    Dans Word, le w:sectPr ferme la section précédente. On affecte donc
    l'orientation du sectPr aux éléments qui le précèdent jusqu'au prochain
    sectPr. Cela permet de respecter les tableaux/figures déjà placés en
    paysage par l'utilisateur sans décider à sa place.
    """
    children = list(body)
    result = {i: 'portrait' for i in range(len(children))}
    start = 0
    found = False
    for idx, child in enumerate(children):
        sect_pr = _element_sectpr(child)
        if sect_pr is None:
            continue
        found = True
        orient = _sectpr_orientation(sect_pr)
        for j in range(start, idx + 1):
            result[j] = orient
        start = idx + 1
    if not found:
        return result
    if start < len(children):
        # Les éléments après le dernier sectPr gardent l'orientation de la
        # section finale si elle est disponible, sinon portrait.
        last_orient = result.get(start - 1, 'portrait')
        for j in range(start, len(children)):
            result[j] = last_orient
    return result

# =========================================================
# PARSER PRINCIPAL
# =========================================================

def parse_document(file_path: str) -> DocumentModel:
    """
    Parse un document DOCX et retourne un DocumentModel riche.

    NE DÉTRUIT JAMAIS le contenu original.
    Préserve : paragraphes, tableaux, images, styles, hiérarchie.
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
    numbering_counters = {}

    # ── Parcourir TOUS les éléments du corps (paragraphes ET tableaux) ──
    body = doc.element.body
    orientation_by_body_index = _body_orientation_by_index(body)

    # Créer un index des tables pour accès rapide
    table_index = {id(t._element): t for t in doc.tables}
    table_order = {id(t._element): idx for idx, t in enumerate(doc.tables)}

    for body_index, element in enumerate(body):
        source_orientation = orientation_by_body_index.get(body_index, 'portrait')
        tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag

        if tag == 'p':
            # ── PARAGRAPHE ──
            # Trouver le paragraphe python-docx correspondant
            para_obj = None
            try:
                for p in doc.paragraphs:
                    if p._element is element:
                        para_obj = p
                        break
            except Exception:
                pass

            if para_obj is None:
                # Fallback : extraire le texte directement du XML
                text = ''.join(
                    node.text or ''
                    for node in element.iter(qn('w:t'))
                )
                if text.strip():
                    block = DocumentBlock(
                        block_type='paragraph',
                        position=position,
                        text=text,
                        raw_xml=element,
                        page_orientation=source_orientation,
                    )
                    blocks.append(block)
                    text_parts.append(text)
                    position += 1
                continue

            props = _extract_para_props(para_obj)
            text = props['text']
            numbering_prefix = ""
            num_info = _paragraph_numbering_info(para_obj)
            if num_info:
                num_id, ilvl, num_fmt = num_info
                counter_key = (num_id, ilvl)
                numbering_counters[counter_key] = numbering_counters.get(counter_key, 0) + 1
                numbering_prefix = _format_numbering_prefix(num_fmt, numbering_counters[counter_key])
            formatted_text = _extract_formatted_para_text(para_obj, text, numbering_prefix=numbering_prefix) if text.strip() else ""
            has_native_object = _paragraph_has_large_native_object(element)

            # Images ancrées dans ce paragraphe : elles doivent être extraites même
            # si le paragraphe ne contient aucun texte visible. C'était la cause
            # principale des figures perdues.
            extracted_images = []
            image_extents = _extract_image_extents_cm_from_paragraph(element)
            for img_idx, rid in enumerate(_extract_image_rids_from_paragraph(element), start=1):
                img_path = _save_related_image(doc, rid, file_path, position, img_idx)
                if img_path:
                    width_cm, height_cm = (0.0, 0.0)
                    if img_idx - 1 < len(image_extents):
                        width_cm, height_cm = image_extents[img_idx - 1]
                    extracted_images.append((img_idx, img_path, width_cm, height_cm))

            if has_native_object:
                xml_b64 = _serialize_native_object(element)
                if xml_b64:
                    blocks.append(DocumentBlock(
                        block_type='object',
                        position=position,
                        text=text,
                        formatted_text=xml_b64,
                        raw_xml=element,
                        page_orientation=source_orientation,
                    ))
                    text_parts.append('[OBJECT]')

            elif text.strip():
                # Calcul du score de titre
                score, level = _compute_heading_score(
                    text,
                    props['word_style'],
                    props['is_bold'],
                    props['is_uppercase'],
                    props['is_centered'],
                    props['font_size'],
                    props['spacing_before'],
                )

                block = DocumentBlock(
                    block_type='paragraph',
                    position=position,
                    text=text,
                    formatted_text=formatted_text,
                    raw_xml=element,
                    page_orientation=source_orientation,
                    word_style=props['word_style'],
                    is_bold=props['is_bold'],
                    is_uppercase=props['is_uppercase'],
                    is_centered=props['is_centered'],
                    font_size=props['font_size'],
                    indent_level=props['indent_level'],
                    spacing_before=props['spacing_before'],
                    spacing_after=props['spacing_after'],
                    heading_score=score,
                    heading_level=level,
                )
                blocks.append(block)
                text_parts.append(text)

            for img_idx, img_path, width_cm, height_cm in extracted_images:
                blocks.append(DocumentBlock(
                    block_type='image',
                    position=position + (img_idx / 100.0),
                    text='',
                    raw_xml=element,
                    page_orientation=source_orientation,
                    image_path=img_path,
                    image_width_cm=width_cm,
                    image_height_cm=height_cm,
                ))
                text_parts.append(f"[IMAGE] {img_path}")

            if not text.strip() and not extracted_images and not has_native_object:
                position += 1
                continue

        elif tag == 'tbl':
            # ── TABLEAU ──
            table_obj = table_index.get(id(element))
            table_data = _extract_table_data(table_obj) if table_obj else []
            table_text = _table_to_text(table_data)

            block = DocumentBlock(
                block_type='table',
                position=position,
                text=table_text,
                raw_xml=element,
                page_orientation=source_orientation,
                table_data=table_data,
                table_index=table_order.get(id(element)),
            )
            blocks.append(block)
            if table_text.strip():
                text_parts.append(f"[TABLEAU]\n{table_text}")

        position += 1

    # Les informations importantes de page de garde (ex. Année académique)
    # peuvent être placées dans le footer. Elles servent à l'extraction cover,
    # mais ne doivent pas devenir des blocs du body.
    footer_parts = []
    try:
        for section in doc.sections:
            for p in section.footer.paragraphs:
                txt = str(p.text or '').strip()
                if txt and txt not in footer_parts:
                    footer_parts.append(txt)
    except Exception:
        footer_parts = []

    model.blocks = blocks
    model.full_text = '\n'.join(text_parts + footer_parts)

    return model


# =========================================================
# EXTRACTION SECTIONS NON-DESTRUCTIVE
# =========================================================


# Sections techniques dont le contenu source doit être ignoré car SmartFormat
# régénère ses propres pages (sommaire/listes).
# IMPORTANT : liste_abreviations est volontairement exclue. Contrairement aux
# listes de figures/tableaux, elle contient de vraies données utilisateur
# (CAP, CLD, CRA, etc.) et ne doit pas avaler les chapitres suivants.
NAVIGATION_SECTION_KEYS = {"sommaire", "table_matieres", "liste_figures", "liste_tableaux", "liste_images", "plan"}


def _normalize_nav_text(text: str) -> str:
    text = unicodedata.normalize('NFKD', str(text or '').lower())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _is_navigation_title(text: str) -> bool:
    n = _normalize_nav_text(text)
    return bool(re.match(
        r"^(sommaire|table des matieres|table de matiere|plan|plan detaille|plan détaillé|plan de l expose|plan de l’expose|"
        r"liste des figures?|liste des tableaux?|liste des tableaux et figures?|liste des tableaux et figure|"
        r"liste des images?|liste des illustrations|table des figures?|table des tableaux?|"
        r"liste des sigles|liste des sigles et abreviations|liste des sigles et abréviations|"
        r"sigles et abreviations|sigles et abréviations|liste des acronymes|sigles|acronymes)$",
        n,
    ))


def _is_manual_navigation_outline_line(text: str, expected_keys: list | None = None) -> bool:
    """Ligne probable d'une ancienne table/sommaire saisi(e) à la main.

    Cette détection est utilisée uniquement quand on est déjà dans une section
    de navigation (table_matieres/sommaire/liste_*). Elle évite que les lignes
    de plan comme "Introduction générale", "Chapitre 1" ou "1.1 ..."
    soient prises pour du vrai contenu.
    """
    t = ' '.join(str(text or '').strip().split())
    if not t:
        return False
    if _is_navigation_title(t) or _looks_like_navigation_entry(t) or _looks_like_toc_entry(t):
        return True
    from app.services.section_normalizer import normalize_key
    key = normalize_key(t)
    if expected_keys and key in set(expected_keys):
        return True
    # Entrées de plan sans numéro de page : Chapitre 1 : ..., 1 ..., 1.1 ..., a) ...
    if re.match(r'^(chapitre\s+[ivxlcdm\d]+\b|[ivxlcdm]{1,8}\s*[\.\-\)]\s+|\d+(?:\.\d+)*\.?\s+|[a-z]\)\s+)', t, re.I):
        return True
    # Formes fréquentes de tables manuelles de projet.
    n = _normalize_nav_text(t)
    if n in {
        'resume abstract', 'resume abstrat', 'resume, abstrat',
        'liste abreviations', 'liste des abreviations',
        'liste des tableaux et figure', 'liste des tableaux et figures',
        'annexe', 'annexes', 'references bibliographiques', 'conclusion generale'
    }:
        return True
    return False


def _looks_like_actual_body_after_navigation(text: str) -> bool:
    """Vrai si la ligne suivante ressemble à du contenu réel, pas à une entrée de plan.

    Les tables manuelles de projet peuvent lister les titres sans numéros de
    page. On ne quitte donc une table manuelle que si le titre rencontré est
    suivi d'un paragraphe narratif suffisamment long.
    """
    t = ' '.join(str(text or '').strip().split())
    if not t or t == '[OBJECT]':
        return False
    if len(t) < 120:
        return False
    if _is_manual_navigation_outline_line(t):
        return False
    if re.match(r'^(chapitre\s+|[ivxlcdm]+\s*[\.\-\)]|\d+(?:\.\d+)*\.?\s+)', t, re.I):
        return False
    return True


def _looks_like_navigation_entry(text: str) -> bool:
    """Entrées de sommaire/listes saisies manuellement : jamais du contenu normal."""
    t = ' '.join(str(text or '').strip().split())
    if not t:
        return False
    if _looks_like_toc_entry(t):
        return True
    # Figure 1 : ... 8 / Tableau 2 ... 15
    if re.match(r"^(Figure|Fig\.|Image|Photo|Sch[ée]ma|Tableau|Table)\s*\d+\b", t, re.I) and re.search(r"\s+\d{1,4}\s*$", t):
        return True
    return False

def _looks_like_toc_entry(text: str) -> bool:
    """Détecte les entrées de sommaire/listes : titre + numéro de page."""
    t = ' '.join(str(text).strip().split())
    if not t:
        return False
    if re.search(r'\.{3,}\s*\d+\s*$', t):
        return True
    # CHAPITRE I ... 8 / RESUME 6 / I.1. Définition ... 9.
    # Prudence : "Étape 1 — Pivot : 2" finit par un chiffre mais n'est pas une
    # entrée de sommaire. Sans points de suite, on exige une ligne très
    # documentaire (CHAPITRE/I./1. ou titre entièrement en majuscules).
    if re.match(r'^(CHAPITRE\s+|[IVXLCDM]+\.|\d+\.)', t, re.IGNORECASE):
        if re.search(r'\s+\d{1,4}\s*$', t) and len(t) <= 140:
            return True
    if t == t.upper() and re.match(r'^[A-ZÉÈÀÂÊÎÔÛÇ][A-ZÉÈÀÂÊÎÔÛÇ\s\'’\-]{2,}', t) and re.search(r'\s+\d{1,4}\s*$', t) and len(t) <= 140:
        return True
    return False

def _is_table_caption(text: str) -> bool:
    # Exige un numéro pour ne pas confondre "TABLE DES MATIÈRES" avec une légende.
    return bool(re.match(r'^\s*(Tableau|Table)\s*\d+[\s\.:\-–—]+\S', str(text), re.IGNORECASE))


def _is_figure_caption(text: str) -> bool:
    return bool(re.match(r'^\s*(Figure|Fig\.|Image|Photo|Sch[ée]ma)\s*\d*[\s\.:\-–—]+\S', str(text), re.IGNORECASE))


def _strip_caption_prefix(text: str) -> str:
    t = str(text).strip()
    t = re.sub(r'^\s*(Tableau|Table|Figure|Fig\.|Image|Photo|Sch[ée]ma)\s*\d*\s*[:\.\-–—]?\s*', '', t, flags=re.IGNORECASE)
    return t.strip() or "[Titre à compléter]"


def _make_unique_key(base: str, used: set) -> str:
    base = re.sub(r'[^a-z0-9_]+', '_', base.lower()).strip('_') or 'section'
    key = base
    i = 2
    while key in used:
        key = f"{base}_{i}"
        i += 1
    used.add(key)
    return key


def _roman_main_heading(text: str) -> bool:
    t = str(text).strip()
    return bool(
        re.match(r'^[IVXLCDMivxlcdm]{1,8}(?:\.|\-|\)|\s+)\s*[A-Za-zÀ-ÿ]', t)
        and not re.match(r'^[IVXLCDMivxlcdm]{1,8}\.\d+', t)
    )


def _strip_expose_markdown_markup(text: str) -> str:
    """Nettoyage très limité aux exposés copiés depuis un éditeur Markdown.

    Objectif : enlever les marqueurs visibles (*titre*, **mot**, ---) sans
    modifier le contenu ni le parser global. Cette fonction n'est appelée que
    lorsque doc_type == "expose".
    """
    t = str(text or "").replace("\u00a0", " ").strip()
    if not t:
        return ""
    # Séparateurs Markdown courants, ex. --- / *** / ___
    if re.match(r"^[-–—_*\s]{3,}$", t):
        return ""
    # Ligne entièrement entourée d'étoiles : *II. TITRE* / **A. Sous-titre**
    t = re.sub(r"^\s*\*{1,2}\s*(.*?)\s*\*{1,2}\s*$", r"\1", t)
    # Gras/italique Markdown interne : La *circulation* et **l'excrétion**
    t = re.sub(r"\*\*([^*\n]+?)\*\*", r"\1", t)
    t = re.sub(r"(?<!\w)\*([^*\n]{1,180}?)\*(?!\w)", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def _with_clean_expose_text(block):
    """Nettoie un bloc paragraphe d'exposé sans toucher aux autres types.

    Le bloc est modifié en mémoire uniquement pendant l'extraction des sections.
    Tables, images, objets Word, rapports, mémoires et demandes ne passent pas ici.
    """
    try:
        clean = _strip_expose_markdown_markup(getattr(block, 'text', '') or '')
        formatted = _strip_expose_markdown_markup(getattr(block, 'formatted_text', '') or clean)
        block.text = clean
        block.formatted_text = formatted or clean
    except Exception:
        pass
    return block


def _expose_alpha_subheading(text: str) -> bool:
    """Sous-titre alphabétique d'exposé : A. / B. / C.

    Nécessaire pour éviter que C. Physiologie soit confondu avec le chiffre
    romain C (=100). Limité ensuite au doc_type expose.
    """
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    if not t or len(t) > 120:
        return False
    m = re.match(r"^([A-Z])\.\s+(.+)$", t)
    if not m:
        return False
    label = m.group(1).upper()
    if label in {"I", "V", "X"}:
        # I/V/X peuvent être de vraies grandes parties romaines.
        return False
    title = m.group(2).strip()
    if not title or len(title.split()) > 16:
        return False
    if re.search(r"[.;!?]\s*$", title) and len(title.split()) > 8:
        return False
    return True


def _expose_roman_main_heading(text: str) -> bool:
    """Grand titre interne d'exposé : I., II., III., IV., V. ... X.

    Limité aux chiffres romains usuels de plan (1 à 10) pour ne pas confondre
    A./B./C. avec des sous-titres alphabétiques.
    """
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    m = re.match(r"^([IVXivx]{1,5})(?:\.|\-|\)|\s+)\s*[A-Za-zÀ-ÿ]", t)
    if not m:
        return False
    return m.group(1).upper() in {"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"}


def _memoire_internal_roman_heading(text: str) -> bool:
    """Titre romain interne d'un mémoire, même si le point est collé.

    Exemples acceptés :
      II.ARBRE Coula edulis
      II. ARBRE Coula edulis
      III- HUILE DE NOISETTE

    Sécurité : ne concerne que les chiffres romains, jamais les listes arabes
    1- cause / 2- cause, pour éviter de transformer les énumérations en titres.
    """
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    if not t or len(t) > 120:
        return False
    if re.search(r'[;!?]\s*$', t):
        return False
    if _line_is_technical_or_data(t):
        return False
    m = re.match(r'^([IVXLCDMivxlcdm]{1,8})\s*[\.\-\)]\s*([A-Za-zÀ-ÿ].*)$', t)
    if not m:
        return False
    # I.1 / II.1 / III.2 sont des sous-sections H3, pas des H2.
    if re.match(r'^[IVXLCDMivxlcdm]{1,8}\.\d+', t):
        return False
    title = m.group(2).strip()
    if not title or len(title.split()) > 14:
        return False
    # Évite les phrases narratives commençant par une minuscule après le numéro.
    first = title[0]
    if first.isalpha() and first == first.lower():
        return False
    return True



def _memoire_roman_decimal_subheading(text: str) -> bool:
    """Sous-titre mémoire de niveau 3 : I.1 / II.1 / III.2.

    Cette règle est volontairement limitée au type mémoire et aux parents
    romains. Elle ne touche pas les énumérations arabes comme 1- cause /
    2- cause, afin d'éviter de transformer des listes en titres.
    """
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    if not t or len(t) > 140:
        return False
    # On teste d'abord la structure I.1 / II.1. Le test technique global peut
    # sinon rejeter à tort les sous-titres parce qu'ils contiennent des chiffres.
    m = re.match(r'^([IVXLCDMivxlcdm]{1,8})\.(\d+(?:\.\d+)*)\.?\s+(.+)$', t)
    if not m:
        return False
    title = m.group(3).strip()
    if not title or len(title) > 110:
        return False
    if title[0].isalpha() and title[0] == title[0].lower():
        return False
    # Ne pas appliquer le filtre technique au libellé : il rejette à tort
    # des titres académiques courts comme "Définition d’une huile végétale".
    # Une vraie sous-section courte ne doit pas être une phrase ponctuée longue.
    if len(title.split()) > 16 and re.search(r'[.;:!?]\s*$', title):
        return False
    return True


def _normalize_memoire_roman_decimal_subheading(text: str) -> str:
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    m = re.match(r'^([IVXLCDMivxlcdm]{1,8})\.(\d+(?:\.\d+)*)\.?\s*(.*)$', t)
    if not m:
        return t
    parent = m.group(1).upper()
    nums = m.group(2)
    title = m.group(3).strip()
    base = f"{parent}.{nums}"
    return f"{base}. {title}" if title else base

def _normalize_memoire_internal_roman_heading(text: str) -> str:
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    m = re.match(r'^([IVXLCDMivxlcdm]{1,8})\s*([\.\-\)])\s*(.+)$', t)
    if not m:
        return t
    return f"{m.group(1).upper()}. {m.group(3).strip()}"


def _rapport_projet_internal_roman_heading(text: str) -> bool:
    """Titre interne roman d'un rapport projet : I. / II. / III.

    Même prudence que mémoire : jamais les listes arabes 1- / 2-.
    """
    return _memoire_internal_roman_heading(text)


def _rapport_projet_decimal_subheading(text: str) -> bool:
    """Sous-titre projet : 1.1 / 2.1 / 2.1.1.

    Limité au rapport_projet pour améliorer le rendu sans impacter exposé,
    rapport_stage ni mémoire.
    """
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    if not t or len(t) > 150:
        return False
    m = re.match(r'^(\d+(?:\.\d+)+)\.?\s+(.+)$', t)
    if not m:
        return False
    title = m.group(2).strip()
    if not title or len(title) > 115:
        return False
    # Évite les phrases longues complètes. Les titres peuvent être en minuscule
    # dans les documents étudiants, donc on ne bloque pas sur la casse.
    if len(title.split()) > 16 and re.search(r'[.;:!?]\s*$', title):
        return False
    return True


def _normalize_rapport_projet_decimal_subheading(text: str) -> str:
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    m = re.match(r'^(\d+(?:\.\d+)+)\.?\s*(.*)$', t)
    if not m:
        return t
    nums = m.group(1)
    title = m.group(2).strip()
    return f"{nums}. {title}" if title else nums


def _looks_like_simple_numbered_subtitle(text: str) -> bool:
    """Détecte les petits sous-titres d'exposé/rapport : 1. Avantages.

    Important : une phrase numérotée longue reste une énumération normale.
    Cela évite de transformer tout paragraphe commençant par 1. en titre.
    """
    t = ' '.join(str(text or '').strip().replace('**', '').split())
    m = re.match(r'^\d{1,2}[\.)]\s+(.+)$', t)
    if not m:
        return False
    label = m.group(1).strip()
    if not label or len(label) > 90:
        return False
    if _line_is_technical_or_data(label):
        return False
    # Les sous-titres courts ont rarement une ponctuation de phrase complète.
    if re.search(r'[.;!?]{1}', label):
        return False
    if len(label.split()) > 10:
        return False
    # Évite les phrases narratives en minuscules.
    first = label[0]
    if first.isalpha() and first == first.lower():
        return False
    return True


def _chapter_heading(text: str) -> bool:
    return bool(re.match(r'^\s*CHAPITRE\s+[IVXLCDMivxlcdm\d]+\b', str(text), re.IGNORECASE))


def _strip_internal_heading_marker(text: str) -> str:
    return re.sub(r"^\s*\[H[123]\]\s*", "", str(text or "")).strip()


def _detect_section_key(block, expected_keys: list, doc_type: str, current_key: str = "", min_heading_score: float = 4.5) -> str:
    """Décide si un paragraphe ouvre une vraie section de niveau document."""
    from app.services.section_normalizer import normalize_key

    raw_text = str(block.text or '').strip()
    has_internal_heading_marker = bool(re.match(r"^\s*\[H[123]\]\s*", raw_text))
    text = _strip_internal_heading_marker(raw_text)
    if not text or _looks_like_navigation_entry(text):
        return ""
    if _line_is_technical_or_data(text):
        return ""

    key = normalize_key(text)
    if _is_navigation_title(text) and key in expected_keys:
        return key
    style_name = str(block.word_style or "").lower()
    explicit_heading_style = style_name.startswith(('heading', 'titre')) or 'heading' in style_name or 'titre' in style_name
    score_ok = block.heading_score >= min_heading_score or explicit_heading_style or has_internal_heading_marker
    mapped_expected = key in expected_keys

    # Une section déjà ouverte ne doit pas se réouvrir sur un sous-titre qui
    # porte le même rôle (ex. dans un mémoire : "II. METHODES" à l'intérieur
    # de "MATERIEL ET METHODES"). Sinon le marqueur [SECTION_TITLE] fuit dans
    # le contenu final après fusion des sections.
    if (
        doc_type in {"memoire", "rapport_stage", "rapport_projet"}
        and mapped_expected
        and key == str(current_key or "").strip()
        and not _chapter_heading(text)
    ):
        return ""

    # Les légendes ne sont jamais des sections.
    if _is_table_caption(text) or _is_figure_caption(text):
        return ""

    if doc_type == 'demande':
        return ""

    if doc_type == 'expose':
        # Exposé : seules les sections attendues par la charte ouvrent une page
        # (sommaire, introduction, conclusion, références). Les parties I-,
        # II-, III- restent des titres internes, pas des sections autonomes.
        if mapped_expected:
            return key
        return ""

    # Mémoire / rapports : la charte est prioritaire.
    if mapped_expected:
        # Sous-entrées internes à un chapitre : I. / II. inconnues ne passent pas ici.
        return key

    # CHAPITRE inconnu : on le préserve comme section additionnelle.
    if score_ok and _chapter_heading(text):
        return normalize_key(text)

    # Un titre romain inconnu à l'intérieur d'un chapitre est une sous-partie, pas une section.
    return ""


def _content_heading_marker(block, doc_type: str) -> str:
    """Retourne [H2]/[H3] pour les titres internes non délimiteurs."""
    text = str(block.text or '').strip()
    if not text:
        return ""
    if _line_is_technical_or_data(text):
        return text
    if _is_table_caption(text) or _is_figure_caption(text):
        return text

    # Décimaux : I.1 / 1.1 = H3 ; simple 1. / I. = H2 selon type.
    if re.match(r'^[IVXLCDMivxlcdm]+\.\d+', text) or re.match(r'^\d+\.\d+', text):
        return f"[H3]{text}"

    if doc_type == 'expose':
        # Exposé : A./B./C. sont des sous-titres alphabétiques, pas des
        # chiffres romains. Ex. "C. Physiologie" doit rester H3.
        if _expose_alpha_subheading(text):
            return f"[H3]{text}"
        # Exposé : les I-, II-, III- ... X- sont des titres internes du développement.
        if _expose_roman_main_heading(text):
            return f"[H2]{text}"
        # Les petits 1. Avantages / 2. Inconvénients sont des sous-titres.
        # Les phrases longues numérotées restent du contenu normal.
        if _looks_like_simple_numbered_subtitle(text):
            return f"[H3]{text}"
        if re.match(r'^\d+[\.)\-]\s+\S', text):
            return text
    else:
        if _roman_main_heading(text) or re.match(r'^\d+[\.)\-]\s+\S', text):
            return f"[H2]{text}"

    level = min(max(int(block.heading_level or 2), 2), 3)
    return f"[H{level}]{text}"


def _append_block(content_parts: list, block, doc_type: str, list_section: bool = False):
    """Convertit un DocumentBlock en texte interne SmartFormat."""
    text = str(block.text or '').strip()
    text_no_internal_marker = _strip_internal_heading_marker(text)

    if block.block_type == 'table':
        caption = ""
        if content_parts and _is_table_caption(content_parts[-1]):
            caption = _strip_caption_prefix(content_parts.pop())

        table_text = "[TABLE]"
        if caption:
            table_text += f"\ncaption={caption}"
        if getattr(block, 'table_index', None) is not None:
            table_text += f"\nref={block.table_index}"
        if getattr(block, 'page_orientation', 'portrait') == 'landscape':
            table_text += "\norientation=landscape"
        if text:
            table_text += f"\ndata={text}"
        content_parts.append(table_text)
        return

    if block.block_type == 'object':
        xml_b64 = str(getattr(block, 'formatted_text', '') or '').strip()
        if xml_b64:
            orient = "landscape=1\n" if getattr(block, 'page_orientation', 'portrait') == 'landscape' else ""
            content_parts.append('[OBJECT]\n' + orient + 'xml_b64=' + xml_b64)
        return

    if block.block_type == 'image':
        caption = ""
        if content_parts and _is_figure_caption(content_parts[-1]):
            caption = _strip_caption_prefix(content_parts.pop())
        img_text = "[IMAGE]"
        if block.image_path:
            img_text += f"\nsrc={block.image_path}"
        if getattr(block, 'image_width_cm', 0.0):
            img_text += f"\noriginal_width_cm={getattr(block, 'image_width_cm', 0.0):.3f}"
        if getattr(block, 'image_height_cm', 0.0):
            img_text += f"\noriginal_height_cm={getattr(block, 'image_height_cm', 0.0):.3f}"
        if getattr(block, 'page_orientation', 'portrait') == 'landscape':
            img_text += "\norientation=landscape"
        if caption:
            img_text += f"\ncaption={caption}"
        content_parts.append(img_text)
        return

    if block.block_type == 'paragraph' and text:
        # Si un ancien rendu a laissé [H2]/[H3] visible dans le DOCX source,
        # on l'utilise comme signal interne mais on ne le conserve jamais dans
        # le texte final.
        if re.match(r"^\s*\[H[23]\]", text):
            level = "2" if text.lstrip().startswith("[H2]") else "3"
            content_parts.append(f"[H{level}]" + text_no_internal_marker)
            return
        if re.match(r"^\s*\[H1\]", text):
            content_parts.append("[H1]" + text_no_internal_marker)
            return

        # Les légendes doivent rester brutes pour être associées au tableau/image suivant.
        # Sinon les marqueurs de gras ou les puces Word peuvent empêcher l'association.
        if _is_table_caption(text_no_internal_marker) or _is_figure_caption(text_no_internal_marker):
            content_parts.append(text_no_internal_marker)
            return

        formatted_text = str(getattr(block, 'formatted_text', '') or text_no_internal_marker).strip()
        if list_section:
            # Les anciennes tables/sommaires/listes saisies à la main sont
            # volontairement ignorées. SmartFormat régénère ses propres pages
            # techniques après analyse finale des titres/captions/tableaux.
            return
        elif _looks_like_navigation_entry(text):
            return
        elif doc_type == 'expose' and _expose_alpha_subheading(text):
            # A./B./C. dans un exposé : vrai sous-titre interne.
            content_parts.append(f"[H3]{text}")
        elif doc_type == 'expose' and _expose_roman_main_heading(text):
            # II./III./IV. dans un exposé : grande partie interne.
            content_parts.append(f"[H2]{text}")
        elif doc_type == 'memoire' and _memoire_roman_decimal_subheading(text):
            # Cas mémoire : I.1 / II.1 / III.2 sont des sous-titres H3.
            # Cette règle reste limitée aux parents romains pour ne pas
            # confondre les énumérations arabes 1- / 2- avec des titres.
            content_parts.append(f"[H3]{_normalize_memoire_roman_decimal_subheading(text)}")
        elif doc_type == 'rapport_projet' and _rapport_projet_decimal_subheading(text):
            # Cas rapport_projet : 2.1 / 2.1.1 sont des sous-titres internes,
            # pas de nouvelles grandes sections.
            content_parts.append(f"[H3]{_normalize_rapport_projet_decimal_subheading(text)}")
        elif doc_type == 'memoire' and _memoire_internal_roman_heading(text):
            # Cas mémoire : "II.ARBRE Coula edulis" est un vrai H2 même si
            # l'utilisateur a collé le point au mot. On limite volontairement
            # cette règle aux chiffres romains pour ne pas convertir les listes
            # arabes "1- cause / 2- cause" en sous-titres.
            content_parts.append(f"[H2]{_normalize_memoire_internal_roman_heading(text)}")
        elif doc_type == 'rapport_projet' and _rapport_projet_internal_roman_heading(text):
            content_parts.append(f"[H2]{_normalize_memoire_internal_roman_heading(text)}")
        elif block.heading_score >= 4.5 or block.heading_level >= 2:
            content_parts.append(_content_heading_marker(block, doc_type))
        else:
            content_parts.append(formatted_text)


def extract_sections_from_model(
    model,
    expected_keys: list,
    min_heading_score: float = 4.5,
    doc_type: str = "memoire",
) -> dict:
    """
    Extraction non destructive : découpe seulement sur les vraies grandes sections.
    Les sous-titres restent dans leur section avec [H2]/[H3].

    Amélioration importante : le titre original de chaque section est conservé avec
    [SECTION_TITLE]. Le builder peut donc afficher "CHAPITRE II : METHODOLOGIE"
    au lieu d'imposer un titre de charte comme "MATÉRIEL ET MÉTHODES".
    """
    blocks = model.blocks
    if not blocks:
        return {}

    sections_raw = {}
    used_keys = set()
    current_key = ""
    current_title = ""
    current_parts = []

    def flush():
        nonlocal current_key, current_title, current_parts
        if current_key:
            parts = []
            if current_title:
                parts.append(f"[SECTION_TITLE]{current_title}")
            parts.extend(p for p in current_parts if str(p).strip())
            value = '\n\n'.join(parts).strip()
            if current_key in sections_raw and value:
                sections_raw[current_key] = (sections_raw[current_key].rstrip() + '\n\n' + value).strip()
            elif current_key not in sections_raw:
                sections_raw[current_key] = value
        current_parts = []
        current_title = ""

    def next_nonempty_paragraph_text(start_index: int) -> str:
        for nb in blocks[start_index + 1:]:
            if getattr(nb, 'block_type', '') == 'paragraph':
                nt = str(getattr(nb, 'text', '') or '').strip()
                if nt:
                    return nt
            elif getattr(nb, 'block_type', '') in {'table', 'image', 'object'}:
                return '[OBJECT]'
        return ''

    for idx, block in enumerate(blocks):
        if block.block_type == 'paragraph':
            text = str(block.text or '').strip()
            if doc_type == 'expose':
                block = _with_clean_expose_text(block)
                text = str(block.text or '').strip()
            if not text:
                continue

            # Cas clé pour l'exposé :
            # INTRODUCTION doit être une page isolée. Dès que la première partie
            # romaine I-/II-/III- commence, on ferme l'introduction et on ouvre
            # une section technique "developpement" sans titre affiché.
            if doc_type == 'expose' and _expose_roman_main_heading(text):
                # I. INTRODUCTION / V. CONCLUSION doivent rester des sections
                # attendues, pas être avalées par le développement.
                from app.services.section_normalizer import normalize_key
                expose_key = normalize_key(text)
                if expose_key not in set(expected_keys):
                    if current_key != 'developpement':
                        flush()
                        current_key = 'developpement'
                        current_title = ''
                        used_keys.add('developpement')
                    _append_block(current_parts, block, doc_type, list_section=False)
                    continue

            key = _detect_section_key(block, expected_keys, doc_type, current_key, min_heading_score=min_heading_score)
            if key:
                # Si l'on est dans une ancienne table/sommaire manuel(le), ne
                # pas ouvrir de vraies sections sur les lignes de plan. On ne
                # sort de la navigation que lorsqu'un titre est suivi d'un vrai
                # paragraphe de contenu, pas d'une autre entrée de plan.
                if current_key in NAVIGATION_SECTION_KEYS:
                    # Une section de navigation peut être suivie d'une autre
                    # section technique/préliminaire (TABLE DES MATIÈRES →
                    # LISTE DES FIGURES → LISTE DES TABLEAUX → LISTE DES
                    # ABRÉVIATIONS). Dans ce cas on ouvre la nouvelle section.
                    always_open_after_nav = {
                        "sommaire", "table_matieres", "liste_figures",
                        "liste_tableaux", "liste_images", "liste_abreviations",
                        "resume", "abstract", "dedicace", "remerciements",
                    }
                    if key not in always_open_after_nav:
                        nxt = next_nonempty_paragraph_text(idx)
                        if not _looks_like_actual_body_after_navigation(nxt):
                            _append_block(current_parts, block, doc_type, list_section=True)
                            continue
                if current_key in {'table_matieres', 'sommaire'} and _looks_like_toc_entry(text):
                    _append_block(current_parts, block, doc_type, list_section=True)
                    continue

                flush()
                if key not in expected_keys:
                    key = _make_unique_key(key, used_keys)
                else:
                    used_keys.add(key)
                current_key = key
                current_title = _strip_internal_heading_marker(text)
                continue

        if not current_key:
            # avant la première vraie section : page de garde / infos de couverture
            # elles sont traitées ailleurs, on ne les injecte pas dans le body.
            continue

        list_section = current_key in NAVIGATION_SECTION_KEYS
        _append_block(current_parts, block, doc_type, list_section=list_section)

    flush()

    # Ajouter uniquement les clés attendues vides à la fin pour compatibilité.
    # Le builder doit préserver l'ordre des sections réellement détectées.
    for key in expected_keys:
        sections_raw.setdefault(key, '')

    return sections_raw

def extract_full_text(file_path: str) -> str:
    """
    Extrait le texte complet d'un DOCX en préservant paragraphes et tableaux.
    Remplace l'ancienne extract_text_from_docx qui perdait les tableaux.
    """
    model = parse_document(file_path)
    return model.full_text