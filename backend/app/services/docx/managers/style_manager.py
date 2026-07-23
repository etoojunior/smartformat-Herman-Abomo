
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import re


# =========================
# HELPERS INTERNES
# =========================

def _clear_theme_fonts(style):
    rPr = style.element.find(qn("w:rPr"))
    if rPr is None:
        return
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is not None:
        for attr in [
            qn("w:asciiTheme"),
            qn("w:hAnsiTheme"),
            qn("w:eastAsiaTheme"),
            qn("w:cstheme"),
        ]:
            if attr in rFonts.attrib:
                del rFonts.attrib[attr]


def _clear_theme_color(style):
    rPr = style.element.find(qn("w:rPr"))
    if rPr is None:
        return
    color = rPr.find(qn("w:color"))
    if color is not None:
        for attr in [qn("w:themeColor"), qn("w:themeShade"), qn("w:themeTint")]:
            if attr in color.attrib:
                del color.attrib[attr]
        color.set(qn("w:val"), "000000")


# =========================
# STYLE PRINCIPAL
# =========================

def set_style(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)

    _clear_theme_fonts(normal)
    _clear_theme_color(normal)

    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.first_line_indent = Pt(24)
    normal.paragraph_format.widow_control = True

    # ── Heading 1
    h1 = doc.styles["Heading 1"]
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
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.keep_together = True
    h1.paragraph_format.widow_control = True

    # ── Heading 2
    h2 = doc.styles["Heading 2"]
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
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.keep_together = True
    h2.paragraph_format.widow_control = True

    # ── Heading 3
    h3 = doc.styles["Heading 3"]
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
    h3.paragraph_format.keep_with_next = True
    h3.paragraph_format.keep_together = True
    h3.paragraph_format.widow_control = True


# =========================
# PUCES RECONNUES
# =========================

DEFAULT_BULLET = "•"

BULLET_SYMBOLS = [
    "-", "•", "☐", "➤", "✓", "▪", "▸", "◆", "→", "*",
    "✔", "⚫", "⬛", "▣", "○", "‣", "⁃", "◦", "", "", "",
    "\u2756", "\uf0b7", "\u2022",
]

BULLET_REPLACE = {
    "\u2756": DEFAULT_BULLET,
    "\uf0b7": DEFAULT_BULLET,
    "\u2022": DEFAULT_BULLET,
    "": DEFAULT_BULLET,
    "": DEFAULT_BULLET,
    "": DEFAULT_BULLET,
}


def _get_bullet_info(line):
    stripped = str(line or "").strip()
    if not stripped:
        return False, "", 0, ""

    # Important : **texte** est notre marqueur interne de gras, pas une puce "*".
    # Sans cette sécurité, les lignes entièrement en gras comme **Source : ...**
    # deviennent de fausses puces et affichent des astérisques dans le rendu final.
    if stripped.startswith("**"):
        return False, "", 0, stripped

    spaces = len(str(line)) - len(str(line).lstrip())
    # Les documents Word importés contiennent souvent 2 à 4 espaces
    # résiduels avant les puces. Avant, cela créait de faux niveaux de
    # puces. On ne considère un sous-niveau que si l'indentation est nette.
    level = 0
    if spaces >= 16:
        level = 2
    elif spaces >= 8:
        level = 1

    for old, new in BULLET_REPLACE.items():
        if stripped.startswith(old):
            stripped = new + stripped[len(old):]

    for sym in BULLET_SYMBOLS:
        if not stripped.startswith(sym):
            continue
        # L'astérisque n'est une puce que dans le cas "* texte".
        if sym == "*" and not re.match(r"^\*\s+\S", stripped):
            continue
        content = stripped[len(sym):].strip()
        return True, DEFAULT_BULLET, level, content

    return False, "", 0, stripped


# =========================
# FONCTIONS PUBLIQUES
# =========================

def add_heading(doc, text, level=1, new_page=False):
    """
    Ajoute un titre Word.

    new_page=True : uniquement pour une grande partie réelle.
    Les autres titres utilisent keep_with_next / keep_together pour les cas où
    ils tombent presque en bas de page, sans les faire descendre trop tôt.
    """
    if not str(text or "").strip():
        return None

    h = doc.add_heading(str(text).strip(), level=level)
    fmt = h.paragraph_format
    fmt.keep_with_next = True
    fmt.keep_together = (level == 1)
    fmt.widow_control = True
    if new_page:
        fmt.page_break_before = True
    return h


def add_para(doc, text, preserve=False, align=None, italic=False, bold=False):
    """
    Ajoute un paragraphe.

    preserve=True : utilisé pour pseudo-code, code, formules, liens,
    bibliographie, données techniques. Dans ce mode, les tirets, espacements
    internes et énumérations sont conservés.
    """
    if not text or not str(text).strip():
        return

    if preserve:
        for raw_line in str(text).split("\n"):
            line = raw_line.rstrip()
            if not line.strip():
                continue
            _add_plain_paragraph(doc, line, preserve_layout=True, align=align, italic=italic, bold=bold)
        return

    lines = str(text).split("\n")
    bullet_lines = []
    for line in lines:
        line = line.rstrip()
        if not line.strip():
            continue
        is_bullet, sym, level, content = _get_bullet_info(line)
        bullet_lines.append((is_bullet, sym, level, content))

    all_bullets = all(b[0] for b in bullet_lines) if bullet_lines else False
    if all_bullets and len(bullet_lines) > 0:
        for _, sym, level, content in bullet_lines:
            _add_bullet_paragraph(doc, sym, level, content)
        return

    for line in lines:
        line = line.strip()
        if not line:
            continue
        is_bullet, sym, level, content = _get_bullet_info(line)
        if is_bullet:
            _add_bullet_paragraph(doc, sym, level, content)
        else:
            _add_plain_paragraph(doc, line, preserve_layout=False, align=align, italic=italic, bold=bold)


def add_centered_block(doc, text, italic=False, bold=False, size=13):
    """Bloc centré utilisé surtout pour la dédicace."""
    for raw_line in str(text or "").split("\n"):
        line = raw_line.strip()
        if not line:
            doc.add_paragraph()
            continue
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.widow_control = True
        run = p.add_run(line)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.italic = italic
        run.font.bold = bold
        run.font.color.rgb = RGBColor(0, 0, 0)


def _add_bullet_paragraph(doc, sym, level, content):
    p = doc.add_paragraph()
    p.style = "Normal"
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.left_indent = Pt(12 + level * 12)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.widow_control = True

    run = p.add_run(f"{DEFAULT_BULLET}  ")
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0, 0, 0)

    if content:
        _add_formatted_run(p, content)


def _clean_table_artifact_line(line):
    """Nettoie les restes de lignes Word du type "Texte | |".

    Ces lignes apparaissent quand un utilisateur a visuellement placé du texte
    sous un tableau, mais que Word l'a encodé dans une ligne à cellules vides.
    """
    value = str(line or "").strip()
    if "|" not in value:
        return value
    cells = [c.strip() for c in value.split("|")]
    nonempty = [c for c in cells if c]
    if len(nonempty) == 1:
        return nonempty[0]
    return value


def _add_plain_paragraph(doc, line, preserve_layout=False, align=None, italic=False, bold=False):
    line = _clean_table_artifact_line(line)
    p = doc.add_paragraph()
    p.style = "Normal"
    p.alignment = align if align is not None else (WD_ALIGN_PARAGRAPH.LEFT if preserve_layout else WD_ALIGN_PARAGRAPH.JUSTIFY)
    p.paragraph_format.widow_control = True

    if preserve_layout:
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(2)
    else:
        p.paragraph_format.first_line_indent = Pt(24)
        p.paragraph_format.line_spacing = 1.5

    _add_formatted_run(p, line, italic=italic, bold=bold)


def _add_formatted_run(paragraph, text, italic=False, bold=False):
    """Ajoute du texte en respectant les segments **gras** transmis par le parser.

    Les marqueurs **...** sont internes au moteur. Ils ne doivent jamais rester
    visibles et ne doivent jamais être confondus avec une puce.
    """
    raw = str(text or "")
    if not raw:
        return

    # Corrige les marqueurs cassés générés par certains runs Word :
    # "**CAP : **Conseillé" doit afficher CAP : en gras puis le reste normal.
    tokens = re.split(r"(\*\*.*?\*\*)", raw)
    for token in tokens:
        if token == "":
            continue
        is_bold_token = token.startswith("**") and token.endswith("**")
        value = token[2:-2] if is_bold_token else token
        # Nettoyage défensif des astérisques orphelins restants.
        value = value.replace("**", "")
        if value == "":
            continue
        run = paragraph.add_run(value)
        run.bold = True if is_bold_token else bold
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.italic = italic
        run.font.color.rgb = RGBColor(0, 0, 0)
