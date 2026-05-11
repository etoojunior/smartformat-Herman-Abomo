import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Semaphore, Lock
from app.services.ai_service import ask_ai

# --- CONFIGURATION ---
MAX_PARALLEL_REQUESTS = 3
MIN_CHAR_COUNT = 25

# Cache en mémoire
CACHE_IMPROVEMENTS = {}
cache_lock = Lock()

# Limite les appels API simultanés
api_semaphore = Semaphore(MAX_PARALLEL_REQUESTS)


def get_text_hash(text: str):
    """Génère une empreinte unique pour le texte."""
    return hashlib.md5(text.strip().encode("utf-8")).hexdigest()


def clean_ai_response(text: str):
    """
    Nettoie la réponse du modèle pour éviter les phrases inutiles.
    """
    if not text:
        return text

    text = text.strip()

    # Supprimer certaines phrases fréquentes des LLM
    unwanted_starts = [
        "here is",
        "voici",
        "version améliorée",
        "improved version"
    ]

    lower = text.lower()
    for start in unwanted_starts:
        if lower.startswith(start):
            parts = text.split(":", 1)
            if len(parts) > 1:
                return parts[1].strip()

    return text


def improve_section(section_title: str, content: str):
    """
    Améliore une section académique avec cache et gestion des limites API.
    """

    clean_content = content.strip()

    #  Ignorer sections trop courtes
    if not clean_content or len(clean_content) < MIN_CHAR_COUNT:
        return content

    #  Vérification du cache
    content_hash = get_text_hash(clean_content)

    with cache_lock:
        if content_hash in CACHE_IMPROVEMENTS:
            return CACHE_IMPROVEMENTS[content_hash]

    #  Prompt académique amélioré
    prompt = f"""
You are an academic writing expert.

Your task is to improve the following section of an academic document.

Rules:
- Rewrite the text in a formal academic style
- Improve clarity and structure
- Keep the same meaning
- Do not add new information
- Use precise academic vocabulary
- Respond in the SAME language as the input
- Return ONLY the improved text

Section title: {section_title}

Text:
{clean_content}
"""

    try:
        #  Protection rate limit
        with api_semaphore:
            improved_text = ask_ai(prompt, clean_content)

        improved_text = clean_ai_response(improved_text)
        improved_text = remove_section_title(section_title, improved_text)

        #  Sauvegarde cache
        with cache_lock:
            CACHE_IMPROVEMENTS[content_hash] = improved_text

        return improved_text

    except Exception as e:
        print(f"AI error on section '{section_title}': {e}")
        return content


def improve_document_sections(sections_content: dict):
    """
    Améliore toutes les sections d'un document en parallèle.
    """

    improved_sections = {}

    items = list(sections_content.items())

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_REQUESTS) as executor:

        futures = {
            executor.submit(improve_section, title, content): title
            for title, content in items
        }

        for future in futures:
            title = futures[future]

            try:
                improved_sections[title] = future.result()
            except Exception:
                improved_sections[title] = sections_content[title]

    return improved_sections


# --- TEST LOCAL ---
if __name__ == "__main__":

    doc = {
        "Introduction": "ce travail parle de intelligence artificielle et comment on peut organiser les documents.",
        "Méthodologie": "nous avons utilise fastapi et react pour creer le systeme.",
        "Conclusion": "le projet marche bien."
    }

    result = improve_document_sections(doc)

    print(result)

def remove_section_title(section_title: str, text: str):
    """
    Supprime le titre de section si l'IA le répète dans la réponse.
    """
    if not text:
        return text

    cleaned = text.strip()

    title_upper = section_title.upper()

    if cleaned.upper().startswith(title_upper):
        cleaned = cleaned[len(section_title):].strip()

    return cleaned