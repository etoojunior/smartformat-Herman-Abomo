import requests
import os
import json
from pathlib import Path
from dotenv import load_dotenv
from app.utils.text_chunker import split_text_into_chunks

# Source unique : academic_rules.json
# ✅ SOURCE CORRECTE : structure.json
def _load_structures():
    try:
        path = Path(__file__).resolve().parent.parent / "chartes" / "structure.json"

        if not path.exists():
            raise FileNotFoundError(f"Fichier introuvable: {path}")

        with open(path, "r", encoding="utf-8") as f:
            rules = json.load(f)

        result = {}

        for doc_type, sections in rules.items():
            flat = []
            flat += sections.get("pre", [])
            flat += sections.get("body", [])
            flat += sections.get("post", [])

            result[doc_type] = flat

        print("✅ Structures chargées :", list(result.keys()))
        return result

    except Exception as e:
        print("❌ Erreur chargement structure :", e)
        return {}

DOCUMENT_STRUCTURES = _load_structures()

# Charger les variables d'environnement
load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "google/gemini-2.0-flash-001"


def ask_ai(system_prompt: str, text: str) -> str:
    """
    Fonction générique pour envoyer une requête à l'API OpenRouter.
    """

    if not OPENROUTER_API_KEY:
        raise Exception("Clé API OpenRouter non trouvée dans le fichier .env")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL_NAME,
        "temperature": 0.3,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": text
            }
        ]
    }

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        data = response.json()

        if response.status_code != 200:
            raise Exception(f"Erreur API OpenRouter: {data}")

        return data["choices"][0]["message"]["content"].strip()

    except requests.exceptions.RequestException as e:
        raise Exception(f"Erreur de connexion à OpenRouter: {str(e)}")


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
"""

    # découper le texte
    chunks = split_text_into_chunks(text)

    summaries = []

    # MAP STEP
    for chunk in chunks:
        summary = ask_ai(system_prompt, chunk)
        summaries.append(summary)

    # REDUCE STEP
    combined_summary = " ".join(summaries)

    final_prompt = """
You are an academic assistant.

Task:
Combine the following summaries into one concise final summary.

Rules:
- Keep the same language.
- Maximum 5 sentences.
"""

    final_summary = ask_ai(final_prompt, combined_summary)

    return final_summary

# =========================================================
# TEXT ANALYSIS
# =========================================================

def analyze_text(text: str) -> str:
    """
    Analyse le texte pour extraire les informations importantes.
    """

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
"""

    return ask_ai(system_prompt, text)


# =========================================================
# SECTION GENERATION
# =========================================================

def generate_section(section: str, text: str, analysis: str) -> str:
    """
    Génère une section spécifique du document.
    """

    system_prompt = f"""
You are an academic writing assistant.

Context extracted from the document:
{analysis}

Task:
Write the section titled "{section}".

Instructions:
1. Detect the language of the original text.
2. Write in the SAME language.
3. Use an academic tone.

Rules:
- Focus only on the requested section.
- Do NOT translate the text.
- Write clearly and structurally.
"""

    return ask_ai(system_prompt, text)


# =========================================================
# DOCUMENT FORMATTING
# =========================================================

import concurrent.futures

def format_text(text: str, document_type: str) -> str:
    """
    Génère un document structuré en parallélisant les appels API pour gagner du temps.
    """
    structure = DOCUMENT_STRUCTURES.get(document_type)

    if not structure:
        raise ValueError(f"Type de document non supporté: {document_type}")

    # Étape 1 : Analyser le texte (nécessaire pour donner du contexte aux sections)
    analysis = analyze_text(text)

    # Étape 2 : Générer les sections en parallèle
    # On utilise un dictionnaire pour conserver l'ordre des sections
    sections_results = {}

    with concurrent.futures.ThreadPoolExecutor() as executor:
        # On lance toutes les requêtes en même temps
        future_to_section = {
            executor.submit(generate_section, section, text, analysis): section 
            for section in structure
        }

        # On récupère les résultats au fur et à mesure qu'ils arrivent
        for future in concurrent.futures.as_completed(future_to_section):
            section_name = future_to_section[future]
            try:
                sections_results[section_name] = future.result()
            except Exception as e:
                sections_results[section_name] = f"[Erreur de génération : {str(e)}]"

    # Étape 3 : Assembler le document final dans l'ordre de la structure originale
    ordered_sections = []
    for section in structure:
        content = sections_results.get(section, "")
        ordered_sections.append(f"{section}\n{content}\n")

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
"""

    return ask_ai(system_prompt, text)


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
"""

    return ask_ai(system_prompt, text)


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
"""

    return ask_ai(system_prompt, text)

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
- Do NOT explain anything.
- Return ONLY the document type.
"""

    return ask_ai(system_prompt, text)


import json
import re


# DETECTION DE SECTIONS
def detect_sections(text: str):
    """
    Détecte les sections principales d'un document académique ou professionnel.
    Nettoie et valide les résultats retournés par l'IA.
    """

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

Example:
"1. INTRODUCTION" → "INTRODUCTION"

3. Ignore descriptions, figure captions, and annex content.

4. Preserve document order.

5. Return ONLY a valid JSON array.
"""

    # On prend début + fin du document pour plus de contexte
    start = text[:5000]
    end = text[-3000:]
    sample_text = start + "\n...\n" + end

    # Appel à l'IA
    raw_response = ask_ai(system_prompt, sample_text)

    # DEBUG (très utile pendant les tests)
    print("======== RAW AI RESPONSE ========")
    print(raw_response)
    print("=================================")

    try:

        # Extraire le JSON même si l'IA parle autour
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

            # supprimer numérotation
            section = re.sub(
                r"^(?:\d+(\.\d+)*\.?\s+|[IVXivx]+\.\s+|chapitre\s+\d+\s*:?\s*)",
                "",
                section,
                flags=re.IGNORECASE
            )

            # ignorer titres trop longs
            if len(section) > 60:
                continue

            # ignorer certains mots
            if any(word in section.lower() for word in [
                "figure",
                "tableau",
                "annexe a",
                "annexe b",
                "exemple"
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