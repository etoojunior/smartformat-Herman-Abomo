import hashlib
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock, Semaphore
from difflib import SequenceMatcher
from typing import Optional

from app.services.ai_service import ask_ai
from app.services.protection_service import (
    is_protected_section_title,
    is_technical_line,
    is_url_or_reference_line,
)


# =========================================================
# CONFIGURATION
# =========================================================

MAX_PARALLEL_REQUESTS = 1
MIN_CHAR_COUNT = 25
MAX_RETRIES = 2
RETRY_DELAY = 1
MAX_CHUNK_SIZE = 2800
API_COOLDOWN = 1.5

# Par défaut, SmartFormat ne corrige pas automatiquement :
# l'appel explicite /api/improve_sections ou enable_ai_correction=true
# force seulement une correction légère et protégée.
AI_REWRITE_ENABLED = os.getenv("SMARTFORMAT_ENABLE_AI_REWRITE", "false").lower() == "true"


# =========================================================
# CACHE / LIMITER
# =========================================================

CACHE_IMPROVEMENTS = {}
cache_lock = Lock()
api_semaphore = Semaphore(MAX_PARALLEL_REQUESTS)


# =========================================================
# REGEX DE PROTECTION LOCALE
# =========================================================

URL_RE = re.compile(r"(?:https?://|www\.|doi\b|lien\s*:)", re.IGNORECASE)
FIGURE_CAPTION_RE = re.compile(r"^\s*(figure|fig\.)\s*\d*\s*[:\-.]", re.IGNORECASE)
TABLE_CAPTION_RE = re.compile(r"^\s*(tableau|table)\s*\d*\s*[:\-.]", re.IGNORECASE)
BIB_REF_RE = re.compile(r"^\s*(?:\[\d+\]|\(?\d+\)?[\.)])\s+.*(?:\(\d{4}\)|doi|http|press|journal|edition|édition|vol\.)", re.IGNORECASE)
HEADING_PREFIX_RE = re.compile(
    r"^\s*(?:"
    r"CHAPITRE\s+[IVXLCDM\d]+"
    r"|[IVXLCDM]{1,8}\s*[-\.)]"
    r"|\d+(?:\.\d+)*\s*[-\.)]"
    r"|[a-z]\s*[-\.)]"
    r")\s+.+",
    re.IGNORECASE,
)
LIST_TITLE_RE = re.compile(
    r"^\s*(?:table\s+des\s+mati[eè]res|sommaire|liste\s+des\s+figures|liste\s+des\s+tableaux|bibliographie|r[eé]f[eé]rences|annexes?)\s*$",
    re.IGNORECASE,
)
BULLET_RE = re.compile(r"^\s*[-*•▪▸◆→✓✔⚫⬛▣○‣⁃◦\uf0b7\u2022]\s+")


# =========================================================
# UTILITAIRES
# =========================================================

def get_text_hash(text: str) -> str:
    return hashlib.md5(text.strip().encode("utf-8")).hexdigest()


def clean_ai_response(text: str) -> str:
    if not text:
        return text

    text = str(text).strip()
    lower = text.lower()

    unwanted_starts = [
        "here is",
        "voici",
        "version améliorée",
        "version corrigee",
        "version corrigée",
        "improved version",
        "corrected text",
    ]

    for start in unwanted_starts:
        if lower.startswith(start):
            parts = text.split(":", 1)
            if len(parts) > 1:
                return parts[1].strip()

    return text


def remove_section_title(section_title: str, text: str) -> str:
    if not text:
        return text

    cleaned = str(text).strip()
    title = str(section_title or "").strip()

    if title and cleaned.upper().startswith(title.upper()):
        cleaned = cleaned[len(title):].strip()

    return cleaned


def _normalise_correction_mode(correction_mode: Optional[str]) -> str:
    # Pour l'instant, SmartFormat n'autorise qu'une correction légère.
    # Les valeurs "rewrite", "strong", etc. restent volontairement ramenées à "light".
    return "light"


def _looks_like_heading_or_caption(line: str) -> bool:
    value = str(line or "").strip()
    if not value:
        return False

    if LIST_TITLE_RE.match(value):
        return True
    if FIGURE_CAPTION_RE.match(value) or TABLE_CAPTION_RE.match(value):
        return True

    # Titres courts numérotés : on les protège pour éviter que l'IA change la structure.
    if HEADING_PREFIX_RE.match(value) and len(value) <= 160:
        return True

    # Ligne courte majoritairement en majuscules : probable titre.
    letters = [c for c in value if c.isalpha()]
    if letters:
        uppercase_ratio = sum(1 for c in letters if c.isupper()) / max(1, len(letters))
        if len(value) <= 120 and uppercase_ratio >= 0.72 and not value.endswith((".", ";", ":")):
            return True

    return False


def _is_protected_line(line: str) -> bool:
    value = str(line or "").strip()
    if not value:
        return True

    if _looks_like_heading_or_caption(value):
        return True
    if URL_RE.search(value) or is_url_or_reference_line(value) or BIB_REF_RE.match(value):
        return True
    if is_technical_line(value):
        return True

    # Les puces sont conservées dans leur forme. On les laisse corrigeables seulement
    # si elles sont vraiment rédactionnelles et non techniques.
    if BULLET_RE.match(value) and (URL_RE.search(value) or len(value) < MIN_CHAR_COUNT):
        return True

    return False


def _extract_urls(text: str) -> list[str]:
    return re.findall(r"https?://\S+|www\.\S+", str(text or ""), flags=re.IGNORECASE)


def _safe_ai_result(original: str, improved: str) -> bool:
    """Empêche une reformulation forte ou une perte d'information visible."""
    original = str(original or "").strip()
    improved = str(improved or "").strip()

    if not original or not improved:
        return False

    # Ne pas accepter les réponses explicatives.
    bad_prefixes = (
        "voici", "here is", "j'ai", "i have", "version", "correction",
    )
    if improved.lower().startswith(bad_prefixes):
        return False

    # Longueur trop différente = reformulation trop forte ou perte.
    if len(original) >= 80:
        ratio = len(improved) / max(1, len(original))
        if ratio < 0.65 or ratio > 1.45:
            return False

    # Similarité minimale : on veut corriger, pas réécrire.
    if len(original) >= 120:
        sim = SequenceMatcher(None, original.lower(), improved.lower()).ratio()
        if sim < 0.62:
            return False

    # Les URLs doivent rester.
    for url in _extract_urls(original):
        if url not in improved:
            return False

    return True


# =========================================================
# APPEL IA D'UN BLOC NORMAL
# =========================================================

def improve_chunk(section_title: str, chunk: str, correction_mode: str = "light") -> str:
    _normalise_correction_mode(correction_mode)

    prompt = f"""
You are a strict academic proofreading assistant.

Task: LIGHTLY correct the text below.

Rules:
- Correct spelling, grammar, agreement, punctuation, and missing small words only.
- Fix only clearly awkward phrasing when the correction is obvious.
- Keep EXACTLY the same meaning and level of detail.
- Do not rewrite the style.
- Do not add information.
- Do not remove information.
- Do not add titles or sections.
- Do not rename anything.
- Preserve the same language.
- Preserve numbering, bullets, names, technical terms, abbreviations, formulas, URLs and references.
- Return ONLY the corrected text.

Section title:
{section_title}

Text:
{chunk}
"""

    improved_text = ask_ai(prompt, chunk)
    improved_text = clean_ai_response(improved_text)
    improved_text = remove_section_title(section_title, improved_text)

    if not _safe_ai_result(chunk, improved_text):
        print(f"[AI] Correction rejetée car trop forte ou risquée : '{section_title}'")
        return chunk

    return improved_text


# =========================================================
# CORRECTION PROTÉGÉE D'UNE SECTION
# =========================================================

def _flush_safe_buffer(section_title: str, buffer: list[str], output: list[str], correction_mode: str) -> None:
    if not buffer:
        return

    chunk = "\n".join(buffer).strip()
    buffer.clear()

    if len(chunk) < MIN_CHAR_COUNT:
        output.append(chunk)
        return

    content_hash = get_text_hash(f"{section_title}\n{correction_mode}\n{chunk}")

    with cache_lock:
        if content_hash in CACHE_IMPROVEMENTS:
            output.append(CACHE_IMPROVEMENTS[content_hash])
            return

    for attempt in range(MAX_RETRIES):
        try:
            with api_semaphore:
                improved = improve_chunk(section_title, chunk, correction_mode=correction_mode)
                time.sleep(API_COOLDOWN)

            with cache_lock:
                CACHE_IMPROVEMENTS[content_hash] = improved

            output.append(improved)
            return

        except Exception as exc:
            if attempt < MAX_RETRIES - 1:
                print(f"Retry {attempt + 1}/{MAX_RETRIES} for section '{section_title}': {exc}")
                time.sleep(RETRY_DELAY)
            else:
                print(f"[AI] Erreur, bloc conservé sans correction dans '{section_title}': {exc}")
                output.append(chunk)
                return


def improve_section(section_title: str, content: str, force: bool = False, correction_mode: str = "light") -> str:
    correction_mode = _normalise_correction_mode(correction_mode)
    clean_content = str(content or "").strip()

    if not (AI_REWRITE_ENABLED or force):
        print(f"[AI] Correction ignorée pour '{section_title}' (désactivée)")
        return content

    # Sections entières à ne jamais modifier.
    if is_protected_section_title(section_title):
        print(f"[AI] Section protégée, correction ignorée : '{section_title}'")
        return content

    if not clean_content or len(clean_content) < MIN_CHAR_COUNT:
        return content

    lines = str(content or "").splitlines()
    if not lines:
        return content

    output: list[str] = []
    safe_buffer: list[str] = []
    safe_chars = 0

    for raw_line in lines:
        line = str(raw_line)
        stripped = line.strip()

        if not stripped:
            _flush_safe_buffer(section_title, safe_buffer, output, correction_mode)
            output.append("")
            safe_chars = 0
            continue

        if _is_protected_line(stripped):
            _flush_safe_buffer(section_title, safe_buffer, output, correction_mode)
            output.append(line)
            safe_chars = 0
            continue

        # Regrouper les paragraphes normaux pour limiter les appels IA.
        if safe_chars + len(line) > MAX_CHUNK_SIZE:
            _flush_safe_buffer(section_title, safe_buffer, output, correction_mode)
            safe_chars = 0

        safe_buffer.append(line)
        safe_chars += len(line) + 1

    _flush_safe_buffer(section_title, safe_buffer, output, correction_mode)

    improved_text = "\n".join(output).strip()
    return improved_text if improved_text else content


# =========================================================
# CORRECTION DU DOCUMENT
# =========================================================

def improve_document_sections(sections_content: dict, force: bool = False, correction_mode: str = "light") -> dict:
    improved_sections = {}
    items = list((sections_content or {}).items())

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_REQUESTS) as executor:
        futures = {
            executor.submit(
                improve_section,
                title,
                content,
                force,
                correction_mode,
            ): title
            for title, content in items
        }

        for future in futures:
            title = futures[future]
            try:
                improved_sections[title] = future.result()
            except Exception as exc:
                print(f"Error improving '{title}': {exc}")
                improved_sections[title] = sections_content[title]

    return improved_sections


# =========================================================
# TEST LOCAL
# =========================================================

if __name__ == "__main__":
    doc = {
        "Frontend": "Les fichiers de constituée de configuration spécifiques à chaque environnement sont stockés dans le dossier environments.",
        "Bibliographie": "[1] Hoare (1962). Lien : https://doi.org/10.1093/comjnl/5.1.10",
    }
    print(improve_document_sections(doc, force=True, correction_mode="light"))
