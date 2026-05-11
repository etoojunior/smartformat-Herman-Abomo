from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import re


# =========================
# HELPERS INTERNES
# =========================

def _clear_theme_fonts(style):
    rPr = style.element.find(qn('w:rPr'))
    if rPr is None:
        return
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is not None:
        for attr in [
            qn('w:asciiTheme'),
            qn('w:hAnsiTheme'),
            qn('w:eastAsiaTheme'),
            qn('w:cstheme'),
        ]:
            if attr in rFonts.attrib:
                del rFonts.attrib[attr]


def _clear_theme_color(style):
    rPr = style.element.find(qn('w:rPr'))
    if rPr is None:
        return
    color = rPr.find(qn('w:color'))
    if color is not None:
        for attr in [qn('w:themeColor'), qn('w:themeShade'), qn('w:themeTint')]:
            if attr in color.attrib:
                del color.attrib[attr]
        color.set(qn('w:val'), '000000')


# =========================
# STYLE PRINCIPAL
# =========================

def set_style(doc):

    normal = doc.styles['Normal']
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)

    _clear_theme_fonts(normal)
    _clear_theme_color(normal)

    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.first_line_indent = Pt(24)


    # ── Heading 1
    h1 = doc.styles['Heading 1']
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor(0, 0, 0)
    h1.font.all_caps = True
    _clear_theme_fonts(h1)
    _clear_theme_color(h1)

    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(12)
    h1.paragraph_format.first_line_indent = Pt(0)


    # ── Heading 2
    h2 = doc.styles['Heading 2']
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(13)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0, 0, 0)
    _clear_theme_fonts(h2)
    _clear_theme_color(h2)

    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(8)
    h2.paragraph_format.first_line_indent = Pt(0)


    # ── Heading 3
    h3 = doc.styles['Heading 3']
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.color.rgb = RGBColor(0, 0, 0)
    _clear_theme_fonts(h3)
    _clear_theme_color(h3)

    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.space_before = Pt(10)
    h3.paragraph_format.space_after = Pt(6)
    h3.paragraph_format.first_line_indent = Pt(0)


# =========================
# PUCES RECONNUES
# =========================

BULLET_SYMBOLS = [
    '-', '•', '☐', '➤', '✓', '▪', '▸', '◆', '→', '*',
    '✔', '⚫', '⬛', '▣', '○', '‣', '⁃', '◦',
    '\u2756',
]

BULLET_REPLACE = {
    '\u2756': '▪',
}


def _get_bullet_info(line):
    stripped = line.strip()
    if not stripped:
        return False, '', 0, ''

    spaces = len(line) - len(stripped)
    level = 0
    if spaces >= 6:
        level = 2
    elif spaces >= 3:
        level = 1

    for old, new in BULLET_REPLACE.items():
        if stripped.startswith(old):
            stripped = new + stripped[1:]

    for sym in BULLET_SYMBOLS:
        if stripped.startswith(sym):
            content = stripped[len(sym):].strip()
            return True, sym, level, content

    return False, '', 0, stripped


# =========================
# FONCTIONS
# =========================

def add_heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.keep_with_next = True
    return h


def add_para(doc, text):
    if not text:
        return
    if not text.strip():
        return

    lines = text.split("\n")
    
    bullet_lines = []
    for line in lines:
        line = line.rstrip()
        if not line.strip():
            continue
        is_bullet, sym, level, content = _get_bullet_info(line)
        bullet_lines.append((is_bullet, sym, level, content))

    all_bullets = all(b[0] for b in bullet_lines) if bullet_lines else False

    if all_bullets and len(bullet_lines) > 0:
        for is_bullet, sym, level, content in bullet_lines:
            p = doc.add_paragraph()
            p.style = "Normal"
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.left_indent = Pt(12 + level * 12)

            run = p.add_run(f"{sym}  ")
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0, 0, 0)
            if content:
                _add_formatted_run(p, content)
        return

    for line in lines:
        line = line.strip()
        if not line:
            continue

        is_bullet, sym, level, content = _get_bullet_info(line)
        
        if is_bullet:
            p = doc.add_paragraph()
            p.style = "Normal"
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.left_indent = Pt(12 + level * 12)
            run = p.add_run(f"{sym}  ")
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0, 0, 0)
            if content:
                _add_formatted_run(p, content)
        else:
            p = doc.add_paragraph()
            p.style = "Normal"
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _add_formatted_run(p, line)

    return


def _add_formatted_run(paragraph, text):
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2])
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.bold = True
            run.font.color.rgb = RGBColor(0, 0, 0)
        elif part.strip():
            run = paragraph.add_run(part)
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0, 0, 0)