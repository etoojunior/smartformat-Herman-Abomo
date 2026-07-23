from importlib import import_module
import re
import unicodedata

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from app.chartes.structure import STRUCTURE
from app.services.heading_adapter import extract_section_title_marker, to_roman, roman_to_int

from .managers.border_manager import add_page_border, remove_borders_from_last_section
from .managers.numbering_manager import paginate
from .managers.section_manager import add_heading, add_para
from .managers.style_manager import set_style, add_centered_block
from .managers.toc_manager import add_toc, force_update


ACADEMIC_TYPES = {"rapport_stage", "rapport_projet", "memoire", "expose"}
ILLUSTRATION_LIST_TYPES = {"rapport_stage", "rapport_projet", "memoire"}


# =========================================================
# MANUAL NAVIGATION CLEANUP
# =========================================================

MANUAL_NAVIGATION_KEYS = {
    "sommaire",
    "table_matieres",
    "plan",
    "liste_figures",
    "liste_tableaux",
    "liste_images",
}

_MANUAL_NAV_HEADING_RE = re.compile(
    r"^\s*(?:\[H[123]\]\s*)?(?:"
    r"sommaire|table\s+des\s+mati[eè]res|table\s+de\s+mati[eè]re|"
    r"plan\s+d[ée]taill[ée]|plan\s+de\s+l['’]?expos[ée]|plan\s+de\s+l['’]?expose|"
    r"liste\s+des\s+figures|liste\s+des\s+tableaux|liste\s+des\s+images|"
    r"liste\s+des\s+illustrations|table\s+des\s+figures|table\s+des\s+tableaux|"
    r"table\s+des\s+illustrations"
    r")\s*$",
    re.I,
)

_SECTION_TITLE_MARKER_NAV_RE = re.compile(
    r"^\s*\[SECTION_TITLE\]\s*(?:"
    r"sommaire|table\s+des\s+mati[eè]res|table\s+de\s+mati[eè]re|"
    r"plan\s+d[ée]taill[ée]|plan\s+de\s+l['’]?expos[ée]|plan\s+de\s+l['’]?expose|"
    r"liste\s+des\s+figures|liste\s+des\s+tableaux|liste\s+des\s+images|"
    r"liste\s+des\s+illustrations|table\s+des\s+figures|table\s+des\s+tableaux|"
    r"table\s+des\s+illustrations"
    r")\s*$",
    re.I,
)

_EMBEDDED_MANUAL_NAV_RE = re.compile(
    r"^\s*(?:\[SECTION_TITLE\]|\[H[123]\])?\s*(?:"
    r"sommaire|table\s+des\s+mati[eè]res|table\s+de\s+mati[eè]re|"
    r"plan\s+d[ée]taill[ée]|plan\s+de\s+l['’]?expos[ée]|plan\s+de\s+l['’]?expose|"
    r"liste\s+des\s+figures|liste\s+des\s+tableaux|liste\s+des\s+images|"
    r"liste\s+des\s+illustrations|table\s+des\s+figures|table\s+des\s+tableaux|"
    r"table\s+des\s+illustrations"
    r")\s*$",
    re.I | re.M,
)




def _looks_like_navigation_entry(line):
    t = str(line or "").strip().replace("**", "")
    if not t:
        return False
    # Sommaire manuel : titre + numéro page, romain ou arabe.
    if re.search(r"\s+(?:[ivxlcdm]{1,8}|\d{1,4})\s*$", t, re.I) and len(t) <= 140:
        return True
    if re.match(r"^(?:[IVXLCDM]+|\d{1,2})\s*[\.)\-–—]\s*\S", t, re.I) and len(t) <= 90:
        return True
    if re.match(r"^[A-Za-zÀ-ÿ][\wÀ-ÿ\s'’\-]{2,70}\s*\.{2,}\s*\d+\s*$", t):
        return True
    return False


def _looks_like_body_start_after_manual_nav(line, doc_type=None):
    t = str(line or "").strip().replace("**", "")
    t = re.sub(r"^\[H[123]\]\s*", "", t).strip()
    n = _normalize_illustration_title_text(t)
    if not n:
        return False
    if n.startswith(("introduction", "resume", "résumé", "abstract", "chapitre", "premiere partie", "première partie", "partie ")):
        return True
    if doc_type == "expose":
        # Dans les exposés, après le plan manuel, le vrai corps démarre souvent
        # par « I. Généralité sur ... ». Une entrée courte « I. Généralité »
        # reste plutôt une ligne de plan.
        m = re.match(r"^[IVXLCDMivxlcdm]{1,8}\s*[\.)\-–—]?\s+(.+)$", t)
        if m:
            label = m.group(1).strip()
            label_norm = _normalize_illustration_title_text(label)
            if len(label.split()) >= 4 or re.search(r"\b(sur|du|de|des|le|la|les|l['’])\b", label_norm):
                return True
    return False


def _strip_manual_nav_key_content(raw, doc_type=None):
    """Supprime la navigation manuelle mais conserve un corps aval absorbé.

    Cela évite le bug exposé : toute la suite du document peut être rangée sous
    la clé « plan ». On coupe le plan, puis on repart au vrai premier titre du
    corps si on le voit.
    """
    lines = str(raw or "").splitlines()
    if not lines:
        return ""
    header_idx = None
    for idx, line in enumerate(lines):
        if _EMBEDDED_MANUAL_NAV_RE.match(str(line or "").strip()):
            header_idx = idx
            break
    start_scan = 0 if header_idx is None else header_idx + 1
    nav_seen = 0
    blank_seen_after_nav = False
    for j in range(start_scan, len(lines)):
        line = str(lines[j] or "").strip()
        if not line:
            if nav_seen >= 2:
                blank_seen_after_nav = True
            continue
        if _looks_like_navigation_entry(line):
            nav_seen += 1
            continue
        # Premier vrai contenu après plusieurs entrées de plan ou après une
        # séparation blanche nette.
        if (nav_seen >= 2 or blank_seen_after_nav) and _looks_like_body_start_after_manual_nav(line, doc_type=doc_type):
            return "\n".join(lines[j:]).strip()
    return ""

def _sanitize_manual_navigation_sections(content, doc_type=None):
    """Retire les anciennes zones de navigation saisies à la main.

    SmartFormat doit recréer ses propres champs Word automatiques. Les anciens
    sommaires/plans/listes ne doivent donc jamais être repris dans le corps ni
    servir de fallback visible. Cette fonction agit avant le rendu, sur toutes
    les sections et tous les types.
    """
    if not isinstance(content, dict):
        return content

    cleaned = {}
    for key, value in content.items():
        normalized_key = str(key or "").strip().lower().replace(" ", "_")
        raw = str(value or "")

        # Les pages de navigation manuelles sont remplacées par des champs
        # automatiques. Si le parser a aussi rangé le vrai corps dans cette
        # clé (cas fréquent pour les exposés avec plan manuel), on conserve
        # uniquement ce corps aval.
        if normalized_key in MANUAL_NAVIGATION_KEYS:
            cleaned[key] = _strip_manual_nav_key_content(raw, doc_type=doc_type)
            continue

        # Si une section a absorbé un sommaire/plan manuel, cas fréquent quand
        # le Word source est mal structuré, on coupe à partir de ce bloc.
        m = _EMBEDDED_MANUAL_NAV_RE.search(raw)
        if m:
            raw = raw[:m.start()].rstrip()

        cleaned[key] = raw
    return cleaned

def _normalize_illustration_title_text(text):
    value = str(text or "").lower()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"\s+", " ", value).strip()
    return value



def _is_annex_key_or_line(value):
    text = str(value or '').strip().replace('_', ' ')
    text = re.sub(r'^\s*(?:\[SECTION_TITLE\]|\[H[123]\])\s*', '', text, flags=re.I).strip()
    norm = _normalize_illustration_title_text(text)
    return bool(re.match(r'^(annexe|annexes|appendice|appendices)\b', norm))

def _source_has_combined_illustration_list(content):
    """Détecte les pages du type « Liste des tableaux et figures »."""
    if not isinstance(content, dict):
        return False
    patterns = (
        "liste des figures et tableaux",
        "liste des figures et tableau",
        "liste des tableaux et figures",
        "liste des tableaux et figure",
        "liste des illustrations",
        "table des illustrations",
    )
    for key, value in content.items():
        haystacks = [str(key or "")]
        text = str(value or "")
        m = re.search(r"^\s*\[SECTION_TITLE\](.+)$", text, flags=re.M)
        if m:
            haystacks.append(m.group(1))
        haystacks.extend(text.splitlines()[:3])
        for item in haystacks:
            norm = _normalize_illustration_title_text(item)
            if any(p in norm for p in patterns):
                return True
    return False


def _source_section_has_list(content, section_name):
    raw = str((content or {}).get(section_name, "") or "").strip() if isinstance(content, dict) else ""
    if raw:
        # Une page source peut contenir seulement [SECTION_TITLE]. Dans ce cas elle
        # compte quand même comme une intention de liste.
        return True
    if section_name in {"liste_figures", "liste_tableaux"}:
        return _source_has_combined_illustration_list(content)
    return False


def _should_generate_illustration_list(doc_type, section_name, content, entries):
    """Politique sûre par type pour les tables d'illustrations.

    La correction est commune, mais le comportement est piloté par type :
    - demande : jamais ;
    - exposé : seulement si la liste existait dans le document source ;
    - rapport_stage / rapport_projet / mémoire : seulement si la liste existait
      dans la source OU si le type long attend déjà cette liste et des entrées
      fiables sont détectées.

    Important : on ne crée pas une liste dans un exposé juste parce qu'une
    image ou un tableau existe.
    """
    if doc_type == "demande":
        return False
    had_source_page = _source_section_has_list(content, section_name)
    if doc_type == "expose":
        return had_source_page
    if doc_type in ILLUSTRATION_LIST_TYPES:
        return had_source_page or bool(entries)
    return False


def _extract_existing_list_entries(raw, kind="figure"):
    """Extrait les entrées déjà saisies dans LISTE DES FIGURES/TABLEAUX.

    Ces entrées servent de fallback visible dans le champ Word. Elles ne sont
    pas utilisées pour inventer des légendes dans le corps.
    """
    entries = []
    if not raw:
        return entries
    labels = r"Figure|Fig\.|Image|Photo|Sch[ée]ma" if kind == "figure" else r"Tableau|Table"
    rx = re.compile(rf"^\s*(?:[•\-–—▪▸◆→✓✔☐○‣⁃]\s*)?(?:{labels})\s*\d+\s*[:.\-–—]\s*\S", re.I)
    for line in str(raw or "").splitlines():
        line = line.strip().replace("**", "")
        if not line or line.startswith("[SECTION_TITLE]"):
            continue
        if rx.match(line):
            entries.append(line)
    return entries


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
    return cover_module.add_cover, template_module.add_main_content


# =========================================================
# FIX TOC STYLES
# =========================================================

def _fix_illustration_styles(doc):
    for style_name in ["TOC1", "TOC2", "TOC3", "Table of Figures"]:
        try:
            style = doc.styles[style_name]
            style.font.bold = False
            style.font.italic = False
        except KeyError:
            continue


# =========================================================
# HELPERS
# =========================================================

def _write_static_list(doc, text):
    for line in str(text or "").split("\n"):
        line = line.strip()
        if not line or line.startswith("[SECTION_TITLE]"):
            continue
        p = doc.add_paragraph(line)
        p.paragraph_format.keep_together = True
        p.paragraph_format.widow_control = True
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)


def _extract_section_marker(value, fallback_key=""):
    """Retourne un titre lisible depuis [SECTION_TITLE] ou la clé."""
    m = re.search(r"^\s*\[SECTION_TITLE\](.+)$", str(value or ""), re.M)
    if m:
        return m.group(1).strip()
    return _safe_title(fallback_key)


def _clean_heading_marker(text):
    value = str(text or "").strip()
    value = re.sub(r"^\[H[123]\]", "", value).strip()
    return re.sub(r"\s+", " ", value)


def _is_expose_roman_heading(text):
    value = _clean_heading_marker(text).replace("**", "")
    return bool(re.match(r"^[IVXLCDMivxlcdm]{1,8}(?:\s*[-\.\)]\s*|\s+)[A-Za-zÀ-ÿ]", value))


def _normalize_expose_outline_heading(text, expected_seq):
    value = _clean_heading_marker(text).replace("**", "")
    m = re.match(r"^([IVXLCDMivxlcdm]{1,8})(?:\s*[-\.\)]\s*|\s+)(.+)$", value)
    if not m:
        return value.upper()
    title = m.group(2).strip(" :-–—\t")
    return f"{to_roman(expected_seq)}- {title.upper()}"


def _is_simple_numbered_outline_subtitle(text):
    value = _clean_heading_marker(text).replace("**", "")
    m = re.match(r"^\d{1,2}[\.)]\s+(.+)$", value)
    if not m:
        return False
    label = m.group(1).strip()
    if not label or len(label) > 90 or len(label.split()) > 10:
        return False
    if re.search(r"[.;!?]", label):
        return False
    if label[0].isalpha() and label[0] == label[0].lower():
        return False
    return True


def _normalize_simple_outline_subtitle(text, expected_seq):
    value = _clean_heading_marker(text).replace("**", "")
    return re.sub(r"^(\s*)\d{1,2}([\.)])\s+", lambda m: f"{m.group(1)}{expected_seq}{m.group(2)} ", value, count=1)


def _collect_outline_entries(doc_type, structure, content):
    """Construit un sommaire de secours sans pagination figée.

    Le sommaire de secours doit utiliser la même logique que le corps :
    - exposé : I, III, IV devient I, II, III ;
    - titres techniques comme "II- ALGORITHME (PSEUDO-CODE STANDARD)" restent
      de vrais titres ;
    - les anciens sommaires saisis dans le document source ne sont pas repris.
    """
    entries = []
    if not isinstance(content, dict):
        return entries

    all_keys = _ordered_body_keys(doc_type, structure, content)
    post = list(structure.get("post", []))

    seen = set()

    def add_entry(title, level=0):
        clean = str(title or "").strip()
        if not clean:
            return
        clean = _clean_heading_marker(clean)
        if not clean:
            return
        key = clean.lower()
        if key in seen:
            return
        seen.add(key)
        entries.append(("    " * level) + clean)

    expose_part_seq = 1
    expose_subtitle_seq = 1

    # Fallback spécifique rapport_projet : reproduit la hiérarchie rendue dans
    # le corps sans toucher aux autres types.
    rp_h2_seq = 1
    rp_h3_seq = 1
    rp_seen_presentation = False

    def rp_plain(value):
        clean = _clean_heading_marker(value).replace("**", "")
        clean = re.sub(r"^\s*[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", clean)
        return re.sub(r"\s+", " ", clean).strip()

    def rp_signature(value):
        t = rp_plain(value)
        t = re.sub(r"^([IVXLCDMivxlcdm]{1,8}|\d{1,2})\s*[\.\-\)]\s*", "", t).strip()
        t = unicodedata.normalize("NFKD", t.lower())
        t = "".join(ch for ch in t if not unicodedata.combining(ch))
        t = re.sub(r"[^a-z0-9]+", " ", t)
        return re.sub(r"\s+", " ", t).strip()

    def rp_is_presentation(value):
        return rp_signature(value) in {"presentation du projet", "presentation de projet"}

    def rp_letter(value):
        t = rp_plain(value)
        m = re.match(r"^([A-Za-z])\s*[\.)]\s+(\S.*)$", t)
        if not m:
            return False
        letter = m.group(1).lower()
        label = m.group(2).strip()
        if letter in {"i", "v", "x"} and label and (label[0].isupper() or label.isupper()):
            return False
        return True

    def rp_decimal(value):
        return bool(re.match(r"^\d+\.\d+(?:\.\d+)*\.?\s+\S", rp_plain(value)))

    def rp_simple_num(value):
        t = rp_plain(value)
        return bool(re.match(r"^\d{1,2}\s*[\.)\-–—]\s*\S", t)) and not rp_decimal(t)

    def rp_bare_h2(value):
        t = rp_plain(value)
        if not t or len(t) > 95:
            return False
        if rp_letter(t) or rp_decimal(t) or rp_simple_num(t):
            return False
        if re.match(r"^[IVXLCDM]+\s*[\.\-\)]\s+", t, re.I):
            return True
        return t.isupper() or len(t.split()) <= 6

    def rp_norm_h2(value, seq):
        t = rp_plain(value)
        m = re.match(r"^([IVXLCDMivxlcdm]{1,8})\s*[\.\-\)]\s*(.+)$", t)
        if m and not re.match(r"^[IVXLCDMivxlcdm]{1,8}\.\d+", t):
            return f"{m.group(1).upper()}. {m.group(2).strip()}"
        return f"{to_roman(seq)}. {t}"

    def rp_norm_simple(value, seq):
        t = rp_plain(value)
        m = re.match(r"^\d{1,2}\s*[\.)\-–—]\s*(.+)$", t)
        return f"{seq}. {m.group(1).strip()}" if m else t

    def rp_norm_decimal(value, current_roman):
        t = rp_plain(value)
        m = re.match(r"^(\d+(?:\.\d+)+)\.?\s*(.*)$", t)
        if not m:
            return t
        nums = m.group(1)
        title = m.group(2).strip()
        return f"{nums}. {title}" if title else nums

    def rp_decimal_level(value, current_roman=None):
        t = rp_plain(value)
        m = re.match(r"^(\d+)\.(\d+(?:\.\d+)*)", t)
        if not m:
            return 2
        first = int(m.group(1) or 0)
        rest = m.group(2)
        current = roman_to_int(current_roman) if current_roman else None
        return 1 if current and first == current and rest.count('.') == 0 else 2

    for key in all_keys:
        raw = str(content.get(key, "") or "")
        if not raw.strip():
            continue
        normalized_key = str(key or "").strip().lower().replace(" ", "_")
        title = _extract_section_marker(raw, key)

        if doc_type == "expose":
            if normalized_key == "developpement":
                pass
            elif _is_expose_roman_heading(title):
                add_entry(_normalize_expose_outline_heading(title, expose_part_seq), 0)
                expose_part_seq += 1
                expose_subtitle_seq = 1
            else:
                add_entry(title.upper(), 0)
        elif doc_type == "rapport_projet":
            # Titre de grande section/chapter : niveau 0.
            add_entry(title.upper(), 0)
            m_ch = re.match(r"^CHAPITRE\s+([IVXLCDM]+|\d+)", title, re.I)
            current_roman = to_roman(int(m_ch.group(1))) if m_ch and m_ch.group(1).isdigit() else (m_ch.group(1).upper() if m_ch else None)
            rp_h2_seq = 1
            rp_h3_seq = 1
        else:
            add_entry(title.upper(), 0)

        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("[H2]"):
                heading = line[4:].strip()
                if doc_type == "expose" and _is_expose_roman_heading(heading):
                    add_entry(_normalize_expose_outline_heading(heading, expose_part_seq), 0)
                    expose_part_seq += 1
                    expose_subtitle_seq = 1
                elif doc_type == "rapport_projet":
                    if rp_is_presentation(heading):
                        if rp_seen_presentation:
                            continue
                        rp_seen_presentation = True
                    if rp_letter(heading):
                        continue
                    if rp_decimal(heading):
                        add_entry(rp_norm_decimal(heading, current_roman), rp_decimal_level(heading, current_roman))
                    elif rp_simple_num(heading):
                        add_entry(rp_norm_simple(heading, rp_h3_seq), 2)
                        rp_h3_seq += 1
                    elif rp_bare_h2(heading):
                        add_entry(rp_norm_h2(heading, rp_h2_seq), 1)
                        rp_h2_seq += 1
                        rp_h3_seq = 1
                    else:
                        add_entry(rp_plain(heading).upper(), 1)
                else:
                    add_entry(heading.upper(), 1 if doc_type != "expose" else 0)
            elif line.startswith("[H3]"):
                heading = line[4:].strip()
                if doc_type == "expose":
                    # Fallback léger pour l'exposé : les H3 sont volontairement
                    # exclus du sommaire papier, mais on garde le compteur juste
                    # au cas où Word actualise ensuite les niveaux 1-3.
                    if _is_simple_numbered_outline_subtitle(heading):
                        expose_subtitle_seq += 1
                    continue
                if doc_type == "rapport_projet":
                    if rp_is_presentation(heading):
                        if rp_seen_presentation:
                            continue
                        rp_seen_presentation = True
                    if rp_letter(heading):
                        continue
                    if rp_decimal(heading):
                        add_entry(rp_norm_decimal(heading, current_roman), rp_decimal_level(heading, current_roman))
                    elif rp_simple_num(heading):
                        add_entry(rp_norm_simple(heading, rp_h3_seq), 2)
                        rp_h3_seq += 1
                    else:
                        add_entry(rp_plain(heading), 2)
                    continue
                add_entry(heading, 2)
            elif doc_type == "rapport_projet":
                # Lignes non marquées mais structurantes dans le projet : 1., a.
                if rp_letter(line):
                    continue
                if rp_simple_num(line):
                    add_entry(rp_norm_simple(line, rp_h3_seq), 2)
                    rp_h3_seq += 1

    for key in post:
        raw = str(content.get(key, "") or "")
        if raw.strip():
            add_entry(_extract_section_marker(raw, key).upper(), 0)

    return entries


def _write_outline_fallback(doc, entries):
    """Affiche un sommaire propre sans faux numéros de page."""
    for entry in entries or []:
        p = doc.add_paragraph(str(entry))
        p.paragraph_format.keep_together = True
        p.paragraph_format.widow_control = True
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)


def _already_numbered_reference(text):
    return bool(re.match(r"^\s*(\[\d+\]|\(?\d+\)?[\.)])\s+", str(text or "")))


def _safe_title(section):
    return str(section or "").replace("_", " ").upper()


def _strip_marker(text):
    _, clean = extract_section_title_marker(text)
    return clean


def _caption_from_block_marker(block, kind):
    """Extrait les légendes depuis [TABLE]/[IMAGE]/[FIGURE]."""
    captions = []
    lines = str(block or "").splitlines()
    marker = "[TABLE]" if kind == "table" else None
    for i, line in enumerate(lines):
        if kind == "table" and line.strip().startswith("[TABLE]"):
            for nxt in lines[i + 1:i + 5]:
                if nxt.strip().startswith("caption="):
                    captions.append(nxt.split("=", 1)[1].strip())
                    break
        if kind == "figure" and (line.strip().startswith("[IMAGE]") or line.strip().startswith("[FIGURE]")):
            for nxt in lines[i + 1:i + 5]:
                if nxt.strip().startswith("caption="):
                    captions.append(nxt.split("=", 1)[1].strip())
                    break
    return captions


def _collect_captions(content, kind="figure", doc_type=None):
    """Collecte statiquement les légendes pour éviter les listes vides.

    Pour rapport_projet, on ignore les anciennes pages/listes manuelles et on
    privilégie les éléments réellement présents dans le corps :
    - figures : une légende n'est retenue que si une image non consommée est
      proche avant elle ; cela évite qu'une simple ligne "Figure X" isolée
      soit ajoutée à la liste ;
    - tableaux : on accepte aussi les légendes non numérotées du type
      "Tableau : Planification du projet" lorsqu'elles précèdent un vrai bloc
      [TABLE].
    """
    out = []
    if not isinstance(content, dict):
        return out

    if kind == "figure":
        regex = re.compile(r"^\s*(Figure|Fig\.|Image|Photo|Sch[ée]ma)\s*\d+\s*[:\.\-–—]\s*(.+)", re.I)
        label = "Figure"
    else:
        regex = re.compile(r"^\s*(Tableau|Table)\s*\d+\s*[:\.\-–—]\s*(.+)", re.I)
        unnumbered_table_regex = re.compile(r"^\s*(Tableau|Table)\s*[:\.\-–—]\s*(.+)", re.I)
        label = "Tableau"

    navigation_like_keys = {
        "table_matieres",
        "sommaire",
        "liste_figures",
        "liste_tableaux",
        "liste_abreviations",
    }

    seen = set()
    marker_caps = []

    def remember(clean):
        clean = str(clean or "").strip()
        if not clean or clean.startswith("["):
            return
        k = clean.lower()
        if k in seen:
            return
        seen.add(k)
        out.append(clean)

    for key, value in content.items():
        # Les annexes sont une zone protégée : elles n'alimentent jamais les
        # listes automatiques de figures/tableaux.
        if _is_annex_key_or_line(key):
            continue

        # Rapport_projet : ne jamais construire les nouvelles listes depuis
        # les anciennes listes manuelles. On évite ainsi les figures/listes
        # inventées par un plan source désorganisé.
        if doc_type == "rapport_projet" and str(key or "") in navigation_like_keys:
            continue

        text = str(value or "")
        lines = text.splitlines()
        # Si une zone ANNEXES est incluse dans le même bloc texte, les légendes
        # situées après ce titre sont ignorées dès la collecte statique.
        for annex_idx, annex_line in enumerate(lines):
            if _is_annex_key_or_line(annex_line):
                lines = lines[:annex_idx]
                text = "\n".join(lines)
                break

        for cap in _caption_from_block_marker(text, "figure" if kind == "figure" else "table"):
            clean = cap.strip()
            if clean and clean.lower() not in seen and not clean.startswith("["):
                marker_caps.append(clean)
                seen.add(clean.lower())

        # Rapport_projet : appairage prudent image -> légende. Une image ne
        # peut alimenter qu'une seule entrée dans la liste des figures. Les
        # captions isolées restent dans le corps du document, mais ne polluent
        # plus la liste.
        pending_images = 0
        in_annex_zone = False
        for i, raw_line in enumerate(lines):
            line = raw_line.strip()
            if not line:
                continue
            if _is_annex_key_or_line(line):
                in_annex_zone = True
                pending_images = 0
                continue
            if in_annex_zone:
                continue

            if kind == "figure" and doc_type == "rapport_projet":
                if line.startswith(("[IMAGE]", "[FIGURE]")):
                    pending_images += 1
                    continue
                m = regex.match(line)
                if m:
                    if pending_images > 0:
                        remember(line)
                        pending_images -= 1
                    continue
                # autre contenu : on laisse pending_images disponible pendant
                # quelques lignes de texte court seulement ; au-delà, la
                # légende n'est plus considérée comme liée à l'image.
                if pending_images > 0 and len(line) > 180:
                    pending_images = 0
                continue

            m = regex.match(line)
            if m:
                remember(line)
                continue

            if kind == "table" and doc_type == "rapport_projet":
                # Cas fréquent : "Tableau : Planification du projet" avant un
                # vrai [TABLE]. On numérote uniquement pour la liste, sans
                # modifier le texte source dans le corps.
                um = unnumbered_table_regex.match(line)
                if um:
                    nearby = any(str(x).strip().startswith("[TABLE]") for x in lines[i + 1:i + 6])
                    if nearby:
                        title = um.group(2).strip()
                        if title:
                            remember(f"Tableau {len(out) + 1} : {title}")

    # Les légendes venant des vrais blocs [TABLE]/[IMAGE] sont souvent déjà
    # débarrassées du préfixe. On ajoute un libellé statique propre.
    for cap in marker_caps:
        if re.match(rf"^{label}\s*\d+", cap, re.I):
            clean = cap
        else:
            clean = f"{label} {len(out) + 1} : {cap}"
        if clean.lower() not in seen:
            out.append(clean)
            seen.add(clean.lower())

    # Heuristique historique conservée seulement hors rapport_projet : pour les
    # projets désorganisés, elle peut créer une figure qui n'existe pas.
    if kind == "figure" and doc_type != "rapport_projet":
        all_text = "\n".join(str(v or "") for v in content.values()).lower()
        norm = all_text.replace("à", "a").replace("é", "e").replace("è", "e").replace("ê", "e")
        has_problem_tree = "arbre a probleme" in norm or "arbres a probleme" in norm
        has_objective_tree = "arbre a objectif" in norm or "arbres a objectif" in norm
        has_fig7 = any(re.match(r"^\s*Figure\s*7\b", x, re.I) for x in out)
        if has_problem_tree and has_objective_tree and not has_fig7:
            entry = "Figure 7 : arbre à problème"
            pos = next((idx for idx, x in enumerate(out) if re.match(r"^\s*Figure\s*8\b", x, re.I)), len(out))
            out.insert(pos, entry)

    return out


def _split_joined_caption_entries(line, kind="figure"):
    """Sépare les cas du type 'Figure 7 ... Figure 8 ...'."""
    text = str(line or "").strip().replace("**", "")
    if not text:
        return []
    labels = r"Figure|Fig\.|Image|Photo|Sch[ée]ma" if kind == "figure" else r"Tableau|Table"
    pattern = re.compile(rf"(?=\b(?:{labels})\s*\d+\s*[:.\-–—])", re.I)
    parts = [p.strip() for p in pattern.split(text) if p.strip()]
    return parts or [text]


def _caption_key(line):
    t = str(line or "").strip().lower().replace("**", "")
    t = re.sub(r"\s+", " ", t)
    m = re.match(r"^(figure|fig\.|image|photo|sch[ée]ma|tableau|table)\s*(\d+)", t, re.I)
    if m:
        return f"{m.group(1).lower()}-{m.group(2)}"
    return t


def _clean_list_entry(line, kind="figure"):
    text = str(line or "").strip().replace("**", "")
    text = re.sub(r"^\s*[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _merge_list_entries(existing, static, kind=None):
    """Prépare le résultat visible des tables d’illustrations.

    Règle de stabilité : lorsque les captions réellement rendues dans le corps
    sont connues, elles sont la source de vérité. On n’ajoute pas les anciennes
    listes saisies du document source par-dessus, sinon les rapports qui avaient
    des numéros irréguliers (Figure 8, 10, 11...) produisent des doublons.

    Les anciennes listes ne servent qu’en secours si aucune caption n’a été
    détectée dans le corps.
    """
    candidates = list(static or []) if static else list(existing or [])
    result = []
    seen = set()
    for raw in candidates:
        guessed_kind = kind
        if guessed_kind is None:
            guessed_kind = "table" if re.match(r"^\s*(Tableau|Table)\s*\d+", str(raw or ""), re.I) else "figure"
        for part in _split_joined_caption_entries(raw, guessed_kind):
            clean = _clean_list_entry(part, guessed_kind)
            if not clean:
                continue
            key = _caption_key(clean)
            if key in seen:
                continue
            seen.add(key)
            result.append(clean)
    return result

# =========================================================
# LIST FIELDS
# =========================================================

def _add_list_field(doc, caption_label, fallback_entries=None):
    """Ajoute une vraie table d’illustrations Word avec résultat de secours.

    Le champ TOC \c sera mis à jour par Word à l'ouverture. Les entrées de
    secours sont placées dans le résultat actuel du champ pour éviter une page
    visuellement vide dans les moteurs qui ne mettent pas les champs à jour.
    """
    fallback_entries = [str(e).strip() for e in (fallback_entries or []) if str(e).strip()]

    p = doc.add_paragraph()
    p.style = "Normal"
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.widow_control = True

    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f' TOC \\h \\z \\c "{caption_label}" '
    run._r.append(instr)

    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run._r.append(fld_sep)

    if fallback_entries:
        for idx, entry in enumerate(fallback_entries):
            if idx:
                run.add_break()
            t = run.add_text(entry)

    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_end)

    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)


def _add_list_of_figures(doc, entries=None):
    # Vraie table d'illustrations Word, avec fallback visible.
    _add_list_field(doc, "Figure", fallback_entries=entries)


def _add_static_illustration_list(doc, entries=None):
    """Écrit une liste d’illustrations statique et fiable.

    Utilisé pour la LISTE DES TABLEAUX afin d'éviter que Word remplace
    le résultat par « Aucune entrée de table d'illustration n'a été
    trouvée » lorsque les légendes source ne sont pas de vrais champs SEQ.
    """
    clean_entries = [str(e).strip() for e in (entries or []) if str(e).strip()]
    for entry in clean_entries:
        p = doc.add_paragraph(entry)
        p.style = "Normal"
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.keep_together = True
        p.paragraph_format.widow_control = True
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)


def _add_list_of_tables(doc, entries=None):
    # Vraie table d'illustrations Word, avec fallback visible.
    _add_list_field(doc, "Tableau", fallback_entries=entries)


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
    """
    Règle principale : préserver l'ordre réel du document utilisateur.
    La charte ne sert qu'à exclure les pré/post sections déjà gérées ailleurs.
    """
    pre = set(structure.get("pre", []))
    post = set(structure.get("post", []))
    body = []
    for key, value in content.items():
        if key in pre or key in post or key == "page_garde":
            continue
        if str(value or "").strip():
            body.append(key)

    if body:
        return body

    # Fallback seulement si aucun contenu source réel n'a été détecté.
    fallback = []
    for key in [structure.get("intro"), *structure.get("chapters", []), structure.get("conclusion")]:
        if key and key in content and str(content.get(key, "")).strip():
            fallback.append(key)
    if doc_type == "expose" and "developpement" in content and str(content.get("developpement", "")).strip():
        fallback.append("developpement")
    return fallback


# =========================================================
# SPECIAL SECTIONS
# =========================================================

def _add_dedicace(doc, text):
    """Présentation spéciale de la dédicace : page dédiée, contenu centré.

    Le titre reste sobre et non italique. Seul le contenu de la dédicace est
    centré en italique, avec une taille plus visible.
    """
    clean = _strip_marker(text).replace("**", "")
    if not clean.strip():
        return
    h = add_heading(doc, "DÉDICACE", level=1, new_page=False)
    if h is not None:
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in h.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(16)
            run.font.bold = True
            run.font.italic = False
    doc.add_paragraph()
    doc.add_paragraph()
    add_centered_block(doc, clean, italic=True, bold=False, size=18)




def _paragraph_is_inside_table(paragraph):
    try:
        parent = paragraph._p.getparent()
        while parent is not None:
            if parent.tag == qn("w:tbl"):
                return True
            parent = parent.getparent()
    except Exception:
        pass
    return False


def _paragraph_has_field(paragraph):
    """Ne pas justifier les champs Word (TOC, listes figures/tableaux)."""
    try:
        for el in paragraph._p.iter():
            if el.tag in {qn("w:fldChar"), qn("w:instrText")}:
                return True
    except Exception:
        pass
    return False


def _postprocess_alignment(doc):
    """Justifie les paragraphes normaux sans toucher aux titres, légendes,
    tableaux, page de garde centrée ou dédicace déjà stylée.
    """
    skip_prefixes = (
        "Figure ", "Tableau ", "Source :", "Lien :", "URL", "DOI",
    )
    for p in doc.paragraphs:
        text = str(p.text or "").strip()
        if not text:
            continue
        if _paragraph_is_inside_table(p):
            continue
        if _paragraph_has_field(p):
            continue
        try:
            style_name = p.style.name.lower() if p.style and p.style.name else ""
        except Exception:
            style_name = ""
        if "heading" in style_name or "titre" in style_name or "caption" in style_name:
            continue
        if text.startswith(skip_prefixes):
            continue
        if re.match(r"^[•\-–—▪▸◆→✓✔☐○‣⁃]\s+", text):
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.widow_control = True
            continue
        # Ne pas casser les blocs de cover/signature déjà alignés manuellement.
        if p.alignment in (WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT):
            continue
        if len(text) < 50 and (text.isupper() or re.match(r"^[ivxlcdm]+\.", text, re.I)):
            continue
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(24)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.widow_control = True

# =========================================================
# DOCUMENT BUILDER
# =========================================================

class DocumentBuilder:
    def __init__(self, doc, data):
        self.doc = doc
        self.data = data

    def build(self):
        doc_type = self.data["document_type"]
        meta = self.data.get("meta", {})
        content = _sanitize_manual_navigation_sections(self.data.get("sections_content", {}), doc_type=doc_type)
        source_file_path = self.data.get("source_file_path")

        structure = STRUCTURE.get(doc_type)
        if not structure:
            raise ValueError(f"Unsupported document type: {doc_type}")

        set_style(self.doc)
        add_cover, add_main_content = _load_template(doc_type)

        # Cover
        cover_section = self.doc.sections[0]
        _apply_cover_margins(cover_section)
        add_cover(self.doc, meta)

        # Demande : format léger.
        if doc_type == "demande":
            _apply_margins(cover_section)
            add_main_content(self.doc, content, meta)
            force_update(self.doc)
            return

        add_page_border(self.doc)

        # =================================================
        # ROMAN SECTION — PRE SECTIONS
        # =================================================
        self.doc.add_section(WD_SECTION.NEW_PAGE)
        remove_borders_from_last_section(self.doc)
        roman_section = self.doc.sections[-1]
        _clean_footer(roman_section)
        _apply_margins(roman_section)
        paginate(roman_section, "roman", 1)

        for section in structure.get("pre", []):
            if section == "page_garde":
                continue

            if section in ("table_matieres", "sommaire"):
                title = "SOMMAIRE" if section == "sommaire" else "TABLE DES MATIÈRES"
                add_heading(self.doc, title, level=1, new_page=False)
                fallback_entries = None
                add_toc(self.doc, fallback_entries=None)
                # SmartFormat garde uniquement un champ TOC automatique. Les
                # anciens sommaires/plans manuels sont supprimés et aucun
                # résultat statique n’est injecté dans la table des matières.
                self.doc.add_page_break()
                continue

            if section == "liste_figures":
                existing = []
                static = _collect_captions(content, "figure", doc_type=doc_type)
                entries = _merge_list_entries(existing, static, kind="figure")
                if not _should_generate_illustration_list(doc_type, section, content, entries):
                    continue
                add_heading(self.doc, "LISTE DES FIGURES", level=1, new_page=False)
                _add_list_of_figures(self.doc, entries=entries)
                self.doc.add_page_break()
                continue

            if section == "liste_tableaux":
                existing = []
                static = _collect_captions(content, "table", doc_type=doc_type)
                entries = _merge_list_entries(existing, static, kind="table")
                if not _should_generate_illustration_list(doc_type, section, content, entries):
                    continue
                add_heading(self.doc, "LISTE DES TABLEAUX", level=1, new_page=False)
                _add_list_of_tables(self.doc, entries=entries)
                self.doc.add_page_break()
                continue

            text = str(content.get(section, "") or "").strip()
            if not text:
                continue

            if section == "dedicace":
                _add_dedicace(self.doc, text)
            else:
                title = "LISTE DES SIGLES ET ABRÉVIATIONS" if section == "liste_abreviations" else _safe_title(section)
                add_heading(self.doc, title, level=1, new_page=False)
                add_para(self.doc, _strip_marker(text))
            self.doc.add_page_break()

        # =================================================
        # ARABIC SECTION — MAIN CONTENT
        # =================================================
        self.doc.add_section(WD_SECTION.NEW_PAGE)
        remove_borders_from_last_section(self.doc)
        arabic_section = self.doc.sections[-1]
        _clean_footer(arabic_section)
        _apply_margins(arabic_section)
        paginate(arabic_section, "arabic", 1)

        all_body_keys = _ordered_body_keys(doc_type, structure, content)
        body_content = {k: content.get(k, "") for k in all_body_keys}
        add_main_content(self.doc, body_content, ordered_keys=all_body_keys, source_file_path=source_file_path)

        # =================================================
        # POST SECTIONS
        # =================================================
        for section in structure.get("post", []):
            text = str(content.get(section, "") or "").strip()
            if not text:
                continue
            text = _strip_marker(text)
            if not text.strip():
                continue

            self.doc.add_page_break()

            if section == "annexes":
                add_main_content(self.doc, {"annexes": text}, ordered_keys=["annexes"], source_file_path=source_file_path)
            elif section in {"references_bibliographiques", "bibliographie"}:
                # Bibliographie commune aux 4 types : chaque référence est
                # fusionnée en un paragraphe justifié, sans retour manuel interne.
                add_main_content(self.doc, {section: text}, ordered_keys=[section], source_file_path=source_file_path)
            else:
                add_heading(self.doc, _safe_title(section), level=1, new_page=False)
                add_para(self.doc, text)

        _postprocess_alignment(self.doc)
        force_update(self.doc)
        _fix_illustration_styles(self.doc)
