import json
import re
from pathlib import Path
from app.services.ai_service import ask_ai, detect_document_type
from app.chartes.structure import STRUCTURE


# =========================
# HELPERS
# =========================

def get_expected_sections(doc_type: str) -> list:
    """
    Liste des clés de sections attendues par la charte, dans l'ordre documentaire.

    Aligné sur STRUCTURE : pre → intro (si défini) → chapters → conclusion (si définie)
    → body (types lettre / demande) → post.
    """
    doc = STRUCTURE.get(doc_type, {})
    parts = []
    parts.extend(doc.get("pre", []))

    intro = doc.get("intro")
    if isinstance(intro, str) and intro.strip():
        parts.append(intro)

    parts.extend(doc.get("chapters", []))

    conclusion = doc.get("conclusion")
    if isinstance(conclusion, str) and conclusion.strip():
        parts.append(conclusion)

    body = doc.get("body")
    if isinstance(body, list):
        parts.extend(body)

    parts.extend(doc.get("post", []))
    return parts


def extract_json(raw_response: str):
    """
    Nettoie la réponse IA et extrait le JSON valide
    """
    try:
        match = re.search(r"\{.*\}", raw_response, re.DOTALL)
        if not match:
            return None

        return json.loads(match.group(0))
    except Exception as e:
        print("❌ Erreur parsing JSON:", e)
        print("RAW:", raw_response)
        return None


# =========================
# MAIN FUNCTION
# =========================

def restructure_document(text: str) -> dict:
    """
    Analyse un document brut et retourne :
    - le type détecté
    - les sections officielles
    - les contenus restructurés (clean JSON)
    """

    # 1. Détecter le type
    doc_type = detect_document_type(text[:2000]).strip().lower()

    # sécurité fallback
    if doc_type not in STRUCTURE:
        doc_type = "memoire"

    # 2. Sections attendues
    expected_sections = get_expected_sections(doc_type)

    # 3. PROMPT PROPRE
    system_prompt = f"""
You are an expert in academic document structuring.

Task:
Reorganize the document into EXACTLY these sections:

{expected_sections}

Rules:
- Respect section names EXACTLY
- Do NOT create new sections
- If content is missing, return empty string ""
- Keep original language
- Keep academic style

Return ONLY valid JSON:
{{
  "sections": [...],
  "sections_content": {{
    "section_name": "content"
  }}
}}
"""

    # 4. APPEL IA (correct)
    raw_response = ask_ai(system_prompt, text)

    # DEBUG utile
    print("====== RAW AI ======")
    print(raw_response)
    print("====================")

    # 5. CLEAN JSON
    parsed = extract_json(raw_response)

    # fallback si l'IA casse
    if not parsed:
        parsed = {
            "sections": expected_sections,
            "sections_content": {s: "" for s in expected_sections}
        }

    # 6. sécuriser sections manquantes
    for sec in expected_sections:
        if sec not in parsed["sections_content"]:
            parsed["sections_content"][sec] = ""

    return {
        "document_type": doc_type,
        "sections": expected_sections,
        "sections_content": parsed["sections_content"]
    }