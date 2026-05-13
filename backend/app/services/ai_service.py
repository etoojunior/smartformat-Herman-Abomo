import requests
import os
import re
import json
from pathlib import Path
from dotenv import load_dotenv
from app.utils.text_chunker import split_text_into_chunks
from app.chartes.structure import STRUCTURE

# Charger les variables d'environnement
load_dotenv(Path(__file__).parent.parent.parent / ".env")

# =========================================================
# CONFIGURATION GROQ
# =========================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"


def ask_ai(system_prompt: str, text: str) -> str:
    """
    Fonction générique pour envoyer une requête à l'API Groq.
    """

    if not GROQ_API_KEY:
        raise Exception("Clé API Groq non trouvée dans le fichier .env")

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        "temperature": 0.3,
        "max_tokens": 2048
    }

    try:
        response = requests.post(
            GROQ_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        data = response.json()

        if response.status_code != 200:
            raise Exception(f"Erreur API Groq: {data}")

        return data["choices"][0]["message"]["content"].strip()

    except requests.exceptions.RequestException as e:
        raise Exception(f"Erreur de connexion à Groq: {str(e)}")


# =========================================================
# TRADUCTION DES CLÉS TECHNIQUES → TITRES LISIBLES
# =========================================================

SECTION_LABELS = {
    # Pages préliminaires
    "page_garde":               "Page de garde",
    "dedicace":                 "Dédicace",
    "remerciements":            "Remerciements",
    "resume":                   "Résumé",
    "abstract":                 "Abstract",
    "table_matieres":           "Table des matières",
    "liste_figures":            "Liste des figures",
    "liste_tableaux":           "Liste des tableaux",
    "liste_abreviations":       "Liste des abréviations",
    "sommaire":                 "Sommaire",

    # Corps du document
    "introduction":             "Introduction",
    "introduction_generale":    "Introduction générale",
    "revue_litterature":        "Revue de littérature",
    "materiel_methodes":        "Matériel et méthodes",
    "resultats_discussion":     "Résultats et discussion",
    "difficultes_rencontrees":  "Difficultés rencontrées",
    "presentation_entreprise":  "Présentation de l'entreprise",
    "analyse_besoins":          "Analyse des besoins",
    "conception":               "Conception",
    "realisation":              "Réalisation",
    "tests_resultats":          "Tests et résultats",
    "conclusion":               "Conclusion",
    "conclusion_generale":      "Conclusion générale",

    # Pages finales
    "references_bibliographiques": "Références bibliographiques",
    "annexes":                  "Annexes",

    # Sections demande/lettre
    "entete_institution":       "En-tête de l'institution",
    "identite_etudiant":        "Identité de l'étudiant",
    "matricule":                "Matricule",
    "filiere":                  "Filière",
    "niveau":                   "Niveau",
    "contact":                  "Contact",
    "date_lieu":                "Date et lieu",
    "destinataire":             "Destinataire",
    "objet":                    "Objet",
    "formule_appel":            "Formule d'appel",
    "corps":                    "Corps de la lettre",
    "formule_politesse":        "Formule de politesse",
    "signature":                "Signature",
    "nom_complet":              "Nom complet",
}


def get_section_label(key: str) -> str:
    """Traduit une clé technique en titre lisible."""
    return SECTION_LABELS.get(key, key.replace("_", " ").title())


def strip_markdown(text: str) -> str:
    """Supprime le markdown parasite (**gras**, *italique*, # titres)."""
    text = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^[-*]\s+", "", text, flags=re.MULTILINE)
    return text.strip()


# =========================================================
# SOURCE UNIQUE : structure.py
# =========================================================

def _load_structures():
    try:
        result = {}
        for doc_type, sections in STRUCTURE.items():
            flat = []
            flat += sections.get("pre", [])
            if sections.get("intro"):
                flat.append(sections["intro"])
            flat += sections.get("chapters", [])
            flat += sections.get("body", [])
            if sections.get("conclusion"):
                flat.append(sections["conclusion"])
            flat += sections.get("post", [])
            result[doc_type] = flat
        print("[OK] Structures chargees :", list(result.keys()))
        return result
    except Exception as e:
        print("[ERREUR] Chargement structure :", e)
        return {}

DOCUMENT_STRUCTURES = _load_structures()


# =========================================================
# TEXT SUMMARIZATION
# =========================================================

def summarize_text(text: str) -> str:

    system_prompt = """
You are an academic assistant.

Task:
Summarize the provided text.

Instructions:
1. Detect the language of the input text.
2. Write the summary in the SAME language.

Rules:
- Never translate the text.
- Keep only the key ideas.
- Maximum 2–3 sentences.
- Return ONLY the summary text.
- Do NOT add any note, explanation, comment, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""

    chunks = split_text_into_chunks(text)
    summaries = []

    for chunk in chunks:
        summary = ask_ai(system_prompt, chunk)
        summaries.append(strip_markdown(summary))

    combined_summary = " ".join(summaries)

    final_prompt = """
You are an academic assistant.

Task:
Combine the following summaries into one concise final summary.

Rules:
- Keep the same language.
- Maximum 5 sentences.
- Return ONLY the final summary text.
- Do NOT add any note, explanation, comment, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""

    final_summary = ask_ai(final_prompt, combined_summary)
    return strip_markdown(final_summary)


# =========================================================
# TEXT ANALYSIS
# =========================================================

def analyze_text(text: str) -> str:
    system_prompt = """
You are an academic analysis assistant.

Task:
Analyze the provided text and extract key information.

Extract:
- Main topic
- Context
- Objectives
- Key ideas

Rules:
- Detect the language of the text.
- Write the result in the SAME language.
- Be concise and structured.
- Return ONLY the analysis.
- Do NOT add any note, explanation, comment, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""
    result = ask_ai(system_prompt, text)
    return strip_markdown(result)


# =========================================================
# SECTION GENERATION
# =========================================================

def generate_section(section_key: str, text: str, analysis: str) -> str:
    section_title = get_section_label(section_key)

    system_prompt = f"""
You are an academic writing assistant.

Context extracted from the document:
{analysis}

Task:
Write the section titled "{section_title}".

Instructions:
1. Detect the language of the original text.
2. Write in the SAME language.
3. Use an academic tone.

Rules:
- Focus only on the requested section.
- Do NOT translate the text.
- Write clearly and structurally.
- Return ONLY the section content, without repeating the section title.
- Do NOT add any note, explanation, comment, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""
    result = ask_ai(system_prompt, text)
    return strip_markdown(result)


# =========================================================
# DOCUMENT FORMATTING
# =========================================================

import concurrent.futures

def format_text(text: str, document_type: str) -> str:
    structure = DOCUMENT_STRUCTURES.get(document_type)

    if not structure:
        raise ValueError(f"Type de document non supporté: {document_type}")

    analysis = analyze_text(text)

    sections_results = {}

    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_to_section = {
            executor.submit(generate_section, section_key, text, analysis): section_key
            for section_key in structure
        }

        for future in concurrent.futures.as_completed(future_to_section):
            section_key = future_to_section[future]
            try:
                sections_results[section_key] = future.result()
            except Exception as e:
                sections_results[section_key] = f"[Erreur de génération : {str(e)}]"

    ordered_sections = []
    for section_key in structure:
        title = get_section_label(section_key)
        content = sections_results.get(section_key, "")
        ordered_sections.append(f"{title}\n{content}\n")

    return "\n".join(ordered_sections)


# =========================================================
# PARAPHRASING
# =========================================================

def paraphrase_text(text: str) -> str:
    system_prompt = """
You are an academic writing assistant.

Task:
Paraphrase the provided text.

Instructions:
1. Detect the language of the input text.
2. The output language MUST be exactly the same as the input language.

Rules:
- NEVER translate the text.
- Keep the same meaning.
- Use different vocabulary and sentence structures.
- Maintain an academic tone.
- Preserve paragraph breaks.
- Return ONLY the paraphrased text.
- Do NOT add any note, explanation, comment, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""
    result = ask_ai(system_prompt, text)
    return strip_markdown(result)


# =========================================================
# TEXT CORRECTION
# =========================================================

def correct_text(text: str) -> str:
    system_prompt = """
You are an academic writing assistant.

Task:
Correct the provided text.

Instructions:
1. Detect the language of the input text.
2. Return the corrected version in the SAME language.

Rules:
- Fix grammar and spelling mistakes.
- Improve sentence clarity.
- Maintain the original meaning.
- Maintain an academic tone.
- Return ONLY the corrected text.
- Do NOT add any note, explanation, comment, list of changes, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""
    result = ask_ai(system_prompt, text)
    return strip_markdown(result)


# =========================================================
# TRANSLATION
# =========================================================

def translate_text(text: str, target_language: str) -> str:
    system_prompt = f"""
You are an academic translation assistant.

Task:
Translate the provided text into {target_language}.

Rules:
- Preserve the original meaning.
- Maintain an academic tone.
- Produce a clear and natural translation.
- Return ONLY the translated text.
- Do NOT add any note, explanation, comment, or preamble.
- Do NOT use markdown formatting (no **, no *, no #).
"""
    result = ask_ai(system_prompt, text)
    return strip_markdown(result)


# =========================================================
# DOCUMENT TYPE DETECTION
# =========================================================

def detect_document_type(text: str) -> str:
    system_prompt = """
You are an academic document classifier.

Task:
Determine the type of the document based on its content.

Possible document types:
- lettre
- demande
- expose
- compte_rendu
- rapport
- rapport_stage
- memoire
- these

Rules:
- Detect the language of the text automatically.
- Return ONLY the document type as a single word.
- Do NOT explain, comment, or add anything else.
"""
    return ask_ai(system_prompt, text)


# =========================================================
# DETECTION DE SECTIONS
# =========================================================

def detect_sections(text: str):
    system_prompt = """
You are an expert document structure analyzer specialized in academic and professional documents.

Your task:
Extract ONLY the MAIN section titles that define the document structure.

Important:
Do NOT extract content lines or descriptions.

Examples of VALID sections:
- Page de garde
- Résumé
- Table des matières
- Introduction
- Revue de littérature
- Méthodologie
- Résultats
- Discussion
- Conclusion
- Références
- Annexes

Examples of INVALID sections:
- "Annexe A : Exemple de document"
- "Figure 1 : ..."
- "Tableau 2 : ..."
- Sentences or paragraph text

Extraction rules:
1. Detect titles written:
   - in uppercase
   - alone on a line
   - with numbering (1., 1.1, I., Chapitre 1)
2. Remove numbering when possible.
3. Ignore descriptions, figure captions, and annex content.
4. Preserve document order.
5. Return ONLY a valid JSON array. No explanation, no comment, no preamble.
"""

    start = text[:5000]
    end = text[-3000:]
    sample_text = start + "\n...\n" + end

    raw_response = ask_ai(system_prompt, sample_text)

    print("======== RAW AI RESPONSE ========")
    print(raw_response)
    print("=================================")

    try:
        match = re.search(r"\[.*\]", raw_response, re.DOTALL)
        if not match:
            print("Aucun JSON détecté dans la réponse IA")
            return []

        clean_response = match.group(0)
        sections = json.loads(clean_response)

        if not isinstance(sections, list):
            return []

        cleaned_sections = []
        seen = set()

        for section in sections:
            if not isinstance(section, str):
                continue

            section = section.strip()

            section = re.sub(
                r"^(?:\d+(\.\d+)*\.?\s+|[IVXivx]+\.\s+|chapitre\s+\d+\s*:?\s*)",
                "",
                section,
                flags=re.IGNORECASE
            )

            if len(section) > 60:
                continue

            if any(word in section.lower() for word in [
                "figure", "tableau", "annexe a", "annexe b", "exemple"
            ]):
                continue

            normalized = section.lower()

            if normalized not in seen:
                cleaned_sections.append(section)
                seen.add(normalized)

        return cleaned_sections

    except Exception as e:
        print("Erreur parsing JSON sections:", e)
        print("Réponse IA brute:", raw_response)
        return []