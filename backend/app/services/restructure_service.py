"""
Service de restructuration NON-DESTRUCTIVE.

Philosophie :
  - PRÉSERVER d'abord le contenu original
  - MAPPER ensuite vers la structure charte
  - NE JAMAIS demander à l'IA de réorganiser/réécrire le contenu

Deux modes :
  1. Depuis DocumentModel (DOCX) → utilise heading_score pour découper
  2. Depuis texte brut (PDF/TXT) → découpage par pattern textuel
"""

import re
import unicodedata
from app.chartes.structure import STRUCTURE
from app.services.section_normalizer import normalize_key, normalize_sections


# =========================================================
# HELPERS
# =========================================================

def get_expected_sections(doc_type: str) -> list:
    """
    Retourne la liste ordonnée des clés de sections pour un type de document.
    Source unique : chartes/structure.py
    """
    doc = STRUCTURE.get(doc_type, {})
    parts = []
    parts.extend(doc.get('pre', []))

    intro = doc.get('intro')
    if isinstance(intro, str) and intro.strip():
        parts.append(intro)
    # Les documents utilisateurs mélangent souvent INTRODUCTION et
    # INTRODUCTION GÉNÉRALE. On accepte les deux comme vrais déclencheurs,
    # sans changer le type choisi par l'utilisateur.
    if doc_type in {"memoire", "rapport_stage", "rapport_projet"}:
        for alt_intro in ("introduction", "introduction_generale"):
            if alt_intro not in parts:
                parts.append(alt_intro)
    if doc_type == "expose" and "plan" not in parts:
        parts.append("plan")

    parts.extend(doc.get('chapters', []))

    conclusion = doc.get('conclusion')
    if isinstance(conclusion, str) and conclusion.strip():
        parts.append(conclusion)
    if doc_type in {"memoire", "rapport_stage", "rapport_projet"}:
        for alt_concl in ("conclusion", "conclusion_generale"):
            if alt_concl not in parts:
                parts.append(alt_concl)

    body = doc.get('body')
    if isinstance(body, list):
        parts.extend(body)

    parts.extend(doc.get('post', []))
    return parts


def _normalize_str(s: str) -> str:
    """Normalise pour comparaison : minuscules, sans accents, sans espaces doubles."""
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r'\s+', ' ', s)
    return s.strip()


# =========================================================
# MODE 1 : depuis DocumentModel (DOCX)
# =========================================================

def _restructure_from_model(doc_model, doc_type: str) -> dict:
    """
    Restructuration depuis un DocumentModel.
    Utilise les heading_score pour identifier les délimiteurs de sections.
    Mappe les titres vers les clés charte.
    PRÉSERVE le contenu exact de chaque section.
    """
    from app.services.structural_parser import extract_sections_from_model

    expected_keys = get_expected_sections(doc_type)

    # Seuil de score par type.
    # Exposé : seuil un peu strict pour éviter les faux titres.
    # Les parties I-, II-, III- restent des titres internes ; elles ne doivent
    # pas devenir des sections autonomes avec nouvelle page.
    if doc_type == "expose":
        min_score = 5.0
    else:
        min_score = 4.5

    # Extraire les sections en utilisant les heading scores
    raw_sections = extract_sections_from_model(
        doc_model,
        expected_keys,
        min_heading_score=min_score,
        doc_type=doc_type,
    )

    # Normaliser les clés (synonymes FR/EN → snake_case charte)
    normalized = normalize_sections(raw_sections)

    # S'assurer que toutes les sections attendues existent
    for key in expected_keys:
        if key not in normalized:
            normalized[key] = ''

    return normalized


# =========================================================
# MODE 2 : depuis texte brut (PDF/TXT ou fallback)
# =========================================================

def _find_section_positions(text: str, expected_keys: list) -> list:
    """
    Cherche les positions des sections dans le texte brut.
    Utilise les labels lisibles des clés charte.
    Retourne: [(charter_key, position), ...]
    """
    from app.services.ai_service import SECTION_LABELS, get_section_label

    positions = []
    norm_text = _normalize_str(text)

    for key in expected_keys:
        # Essayer plusieurs variantes du titre
        label = get_section_label(key)
        variants = [
            label,
            label.upper(),
            label.lower(),
            label.capitalize(),
            key.replace('_', ' '),
            key.replace('_', ' ').upper(),
        ]

        for variant in variants:
            norm_variant = _normalize_str(variant)
            idx = norm_text.find(norm_variant)

            if idx != -1:
                # Retrouver la position dans le texte original
                orig_idx = _find_original_position(text, norm_text, idx, norm_variant)

                if orig_idx != -1:
                    positions.append((key, orig_idx))
                    break

    # Trier par position
    positions.sort(key=lambda x: x[1])
    return positions


def _find_original_position(
    orig_text: str,
    norm_text: str,
    norm_idx: int,
    norm_variant: str,
) -> int:
    """
    Retrouve la position dans le texte original à partir de la position
    dans le texte normalisé. Approximation par ratio.
    """
    if len(norm_text) == 0:
        return -1
    ratio = len(orig_text) / len(norm_text)
    approx = int(norm_idx * ratio)

    # Chercher dans une fenêtre autour de la position approximative
    window = 200
    start = max(0, approx - window)
    end = min(len(orig_text), approx + window + len(norm_variant) * 2)

    sub_text = orig_text[start:end]

    # Chercher les variantes dans la fenêtre
    norm_sub = _normalize_str(sub_text)
    sub_idx = norm_sub.find(norm_variant)

    if sub_idx == -1:
        return -1

    return start + sub_idx


def _restructure_from_text(text: str, doc_type: str) -> dict:
    """
    Restructuration depuis texte brut.
    Découpe par pattern de titre / position approximative.
    PRÉSERVE le contenu original.
    """
    expected_keys = get_expected_sections(doc_type)
    positions = _find_section_positions(text, expected_keys)

    if not positions:
        # Aucun titre détecté : retourner tout sous "introduction"
        return {
            key: (text.strip() if key in ('introduction', 'introduction_generale', 'corps') else '')
            for key in expected_keys
        }

    result = {}

    for i, (key, pos) in enumerate(positions):
        end = positions[i + 1][1] if i + 1 < len(positions) else len(text)

        section_text = text[pos:end]

        # Supprimer la première ligne (le titre lui-même)
        lines = section_text.split('\n')
        if lines:
            lines = lines[1:]  # retirer la ligne de titre
        content = '\n'.join(lines).strip()

        result[key] = content

    # Compléter les sections manquantes
    for key in expected_keys:
        if key not in result:
            result[key] = ''

    return result


# =========================================================
# FONCTION PRINCIPALE
# =========================================================

def non_destructive_restructure(
    doc_type: str,
    doc_model=None,
    text: str = '',
) -> dict:
    """
    Restructuration non-destructive d'un document.

    Choisit automatiquement le mode en fonction des données disponibles :
    - Si doc_model fourni (DOCX) → utilise heading_score
    - Sinon → utilise le texte brut

    JAMAIS de réécriture IA. JAMAIS de reconstruction artificielle.
    Le contenu utilisateur est prioritaire.
    """
    if doc_model is not None and doc_model.blocks:
        return _restructure_from_model(doc_model, doc_type)

    if text and text.strip():
        return _restructure_from_text(text, doc_type)

    # Fallback : structure vide
    return {key: '' for key in get_expected_sections(doc_type)}


# =========================================================
# COMPATIBILITÉ ANCIENNE API
# =========================================================

def restructure_document(text: str) -> dict:
    """
    Compatibilité avec l'ancienne API.
    Utilise le mode texte brut de la restructuration non-destructive.
    NE demande plus à l'IA de réorganiser le contenu.
    """
    from app.services.ai_service import detect_document_type

    # Détecter le type
    try:
        raw_type = detect_document_type(text[:2000]).strip().lower()
        TYPE_MAPPING = {
            'rapport':      'rapport_stage',
            'these':        'memoire',
            'compte_rendu': 'expose',
            'lettre':       'demande',
        }
        doc_type = TYPE_MAPPING.get(raw_type, raw_type)

        if doc_type not in STRUCTURE:
            doc_type = 'memoire'
    except Exception:
        doc_type = 'memoire'

    sections_content = non_destructive_restructure(text=text, doc_type=doc_type)
    expected_keys = get_expected_sections(doc_type)

    return {
        'document_type': doc_type,
        'sections': expected_keys,
        'sections_content': sections_content,
    }