import hashlib
import time

from concurrent.futures import (
    ThreadPoolExecutor
)

from threading import (
    Semaphore,
    Lock
)

from app.services.ai_service import (
    ask_ai
)

from app.utils.text_chunker import (
    split_text_into_chunks
)


# =========================================================
# CONFIGURATION
# =========================================================

MAX_PARALLEL_REQUESTS = 1

MIN_CHAR_COUNT = 25

MAX_RETRIES = 2

RETRY_DELAY = 1

MAX_CHUNK_SIZE = 3500

LONG_SECTION_THRESHOLD = 4000

API_COOLDOWN = 1.5


# =========================================================
# CACHE
# =========================================================

CACHE_IMPROVEMENTS = {}

cache_lock = Lock()


# =========================================================
# API LIMITER
# =========================================================

api_semaphore = Semaphore(
    MAX_PARALLEL_REQUESTS
)


# =========================================================
# HASH
# =========================================================

def get_text_hash(text: str):

    return hashlib.md5(
        text.strip().encode("utf-8")
    ).hexdigest()


# =========================================================
# CLEAN AI RESPONSE
# =========================================================

def clean_ai_response(text: str):

    if not text:
        return text

    text = text.strip()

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


# =========================================================
# REMOVE REPEATED TITLE
# =========================================================

def remove_section_title(
    section_title: str,
    text: str
):

    if not text:
        return text

    cleaned = text.strip()

    title_upper = section_title.upper()

    if cleaned.upper().startswith(title_upper):

        cleaned = cleaned[
            len(section_title):
        ].strip()

    return cleaned


# =========================================================
# IMPROVE ONE CHUNK
# =========================================================

def improve_chunk(
    section_title: str,
    chunk: str
):

    prompt = f"""
You are an academic writing expert.

Your task is to improve the writing quality
of the following academic section.

Rules:
- Keep EXACTLY the same meaning
- Do not add new sections
- Do not add titles
- Do not rename sections
- Do not add explanations
- Improve only the writing style
- Keep the SAME language
- Return ONLY the improved text

Section title:
{section_title}

Text:
{chunk}
"""

    improved_text = ask_ai(
        prompt,
        chunk
    )

    improved_text = clean_ai_response(
        improved_text
    )

    improved_text = remove_section_title(
        section_title,
        improved_text
    )

    return improved_text


# =========================================================
# IMPROVE ONE SECTION
# =========================================================

def improve_section(
    section_title: str,
    content: str
):

    clean_content = str(content).strip()

    # Ignore sections trop courtes
    if (
        not clean_content
        or len(clean_content)
        < MIN_CHAR_COUNT
    ):
        return content

    # Cache
    content_hash = get_text_hash(
        clean_content
    )

    with cache_lock:

        if (
            content_hash
            in CACHE_IMPROVEMENTS
        ):

            return CACHE_IMPROVEMENTS[
                content_hash
            ]

    try:

        # =================================================
        # SECTION COURTE
        # =================================================

        if (
            len(clean_content)
            < LONG_SECTION_THRESHOLD
        ):

            for attempt in range(
                MAX_RETRIES
            ):

                try:

                    with api_semaphore:

                        improved_text = (
                            improve_chunk(
                                section_title,
                                clean_content
                            )
                        )

                        time.sleep(
                            API_COOLDOWN
                        )

                    if (
                        improved_text
                        and improved_text.strip()
                    ):

                        with cache_lock:

                            CACHE_IMPROVEMENTS[
                                content_hash
                            ] = improved_text

                        return improved_text

                except Exception as e:

                    if (
                        attempt
                        < MAX_RETRIES - 1
                    ):

                        print(
                            f"Retry "
                            f"{attempt + 1}/"
                            f"{MAX_RETRIES} "
                            f"for section "
                            f"'{section_title}': "
                            f"{e}"
                        )

                        time.sleep(
                            RETRY_DELAY
                        )

                    else:

                        print(
                            f"AI error on "
                            f"section "
                            f"'{section_title}': "
                            f"{e}"
                        )

                        return content

        # =================================================
        # SECTION LONGUE
        # =================================================

        chunks = split_text_into_chunks(
            clean_content,
            max_chars=MAX_CHUNK_SIZE
        )

        improved_chunks = []

        print(
            f"[AI] Splitting "
            f"'{section_title}' "
            f"into {len(chunks)} chunks"
        )

        for i, chunk in enumerate(chunks):

            chunk_success = False

            for attempt in range(
                MAX_RETRIES
            ):

                try:

                    with api_semaphore:

                        print(
                            f"[AI] "
                            f"Chunk "
                            f"{i+1}/"
                            f"{len(chunks)} "
                            f"({len(chunk)} chars)"
                        )

                        improved_chunk = (
                            improve_chunk(
                                section_title,
                                chunk
                            )
                        )

                        time.sleep(
                            API_COOLDOWN
                        )

                    improved_chunks.append(
                        improved_chunk
                    )

                    chunk_success = True

                    break

                except Exception as e:

                    if (
                        "Request too large"
                        in str(e)
                    ):

                        print(
                            f"[AI] "
                            f"Chunk too large "
                            f"for "
                            f"'{section_title}'"
                        )

                        improved_chunks.append(
                            chunk
                        )

                        chunk_success = True

                        break

                    if (
                        attempt
                        < MAX_RETRIES - 1
                    ):

                        print(
                            f"Retry "
                            f"{attempt+1}/"
                            f"{MAX_RETRIES} "
                            f"for chunk "
                            f"{i+1}: {e}"
                        )

                        time.sleep(
                            RETRY_DELAY
                        )

                    else:

                        print(
                            f"AI failed "
                            f"on chunk "
                            f"{i+1}: {e}"
                        )

            if not chunk_success:

                improved_chunks.append(
                    chunk
                )

        improved_text = "\n\n".join(
            improved_chunks
        )

        # fallback sécurité
        if not improved_text.strip():

            return content

        with cache_lock:

            CACHE_IMPROVEMENTS[
                content_hash
            ] = improved_text

        return improved_text

    except Exception as e:

        print(
            f"AI error on section "
            f"'{section_title}': {e}"
        )

        return content


# =========================================================
# IMPROVE DOCUMENT
# =========================================================

def improve_document_sections(
    sections_content: dict
):

    improved_sections = {}

    items = list(
        sections_content.items()
    )

    with ThreadPoolExecutor(
        max_workers=MAX_PARALLEL_REQUESTS
    ) as executor:

        futures = {

            executor.submit(
                improve_section,
                title,
                content
            ): title

            for title, content in items
        }

        for future in futures:

            title = futures[future]

            try:

                improved_sections[
                    title
                ] = future.result()

            except Exception as e:

                print(
                    f"Error improving "
                    f"'{title}': {e}"
                )

                improved_sections[
                    title
                ] = sections_content[
                    title
                ]

    return improved_sections


# =========================================================
# TEST LOCAL
# =========================================================

if __name__ == "__main__":

    doc = {

        "Introduction":
        "ce travail parle de intelligence "
        "artificielle et comment on peut "
        "organiser les documents.",

        "Méthodologie":
        "nous avons utilise fastapi et "
        "react pour creer le systeme.",

        "Conclusion":
        "le projet marche bien."
    }

    result = improve_document_sections(
        doc
    )

    print(result)