import re
import unicodedata


def _normalize(value: str) -> str:
    """
    Normalisation légère :
    - minuscules
    - suppression accents
    - espaces unifiés
    """
    value = unicodedata.normalize("NFKD", value.lower())
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def find_title_line_start(text: str, section_title: str):
    """
    Cherche un titre dans le texte et retourne :
    - line_start : index du début de toute la ligne
    - title_start : index du titre lui-même

    Retourne (-1, -1) si non trouvé.
    """

    normalized_text = _normalize(text)
    normalized_title = _normalize(section_title)

    # Variantes directes rapides
    variants = [
        section_title,
        section_title.upper(),
        section_title.lower(),
        section_title.capitalize(),
        section_title.title(),
    ]

    for variant in variants:

        idx = text.find(variant)

        if idx != -1:

            line_start = text.rfind("\n", 0, idx)
            line_start = 0 if line_start == -1 else line_start + 1

            return line_start, idx

    # Recherche souple
    pattern = (
        r"(?:^|\n)"
        r"((?:\d+(\.\d+)*\.?\s+|"
        r"[IVXivx]+[\.\s\-]+|"
        r"chapitre\s+[IVXivx\d]+\s*[:\-]?\s*)?"
        + re.escape(normalized_title).replace(r"\ ", r"\s+")
        + r")[\s\n]"
    )

    match = re.search(
        pattern,
        normalized_text,
        re.IGNORECASE | re.MULTILINE
    )

    if match:

        line_start = match.start()

        if normalized_text[line_start] == "\n":
            line_start += 1

        return line_start, line_start

    return -1, -1


def split_text_by_sections(text: str, sections: list) -> dict:
    """
    Sépare le texte selon les sections détectées.
    Gère :
    - titres numérotés
    - majuscules/minuscules
    - accents
    """

    result = {}

    positions = []

    for section in sections:

        line_start, title_start = find_title_line_start(
            text,
            section
        )

        if line_start != -1:
            positions.append(
                (section, line_start, title_start)
            )

    # Tri sécurité
    positions.sort(key=lambda x: x[1])

    for i, (section, line_start, title_start) in enumerate(positions):

        end = len(text)

        if i + 1 < len(positions):
            end = positions[i + 1][1]

        content = text[line_start:end]

        first_newline = content.find("\n")

        if first_newline != -1:
            content = content[first_newline:].strip()
        else:
            content = ""

        result[section] = content

    return result