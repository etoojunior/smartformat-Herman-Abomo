import re


def find_title_line_start(text: str, section_title: str):
    """
    Cherche un titre dans le texte et retourne :
    - line_start : index du début de toute la ligne (incluant le numéro devant)
    - title_start : index du titre lui-même
    Retourne (-1, -1) si non trouvé.
    """

    # Variantes directes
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
            # Trouver le début de la ligne
            line_start = text.rfind("\n", 0, idx)
            line_start = 0 if line_start == -1 else line_start + 1
            return line_start, idx

    # Recherche souple avec numérotation devant
    pattern = (
        r"(?:^|\n)"
        r"((?:\d+(\.\d+)*\.?\s+|[IVXivx]+[\.\s\-]+|chapitre\s+\d+\s*[:\-]?\s*)?"
        + re.escape(section_title)
        + r")[\s\n]"
    )
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        full_line = match.group(1)
        line_start = match.start()
        if text[line_start] == "\n":
            line_start += 1
        title_start = text.find(section_title, line_start)
        if title_start == -1:
            # fallback insensible à la casse
            title_start = line_start
        return line_start, title_start

    return -1, -1


def split_text_by_sections(text: str, sections: list) -> dict:
    """
    Sépare le texte selon les sections détectées.
    Gère les titres avec ou sans numérotation, en majuscules ou non.
    """

    result = {}

    # Calculer tous les line_start d'abord
    positions = []
    for section in sections:
        line_start, title_start = find_title_line_start(text, section)
        positions.append((section, line_start, title_start))

    for i, (section, line_start, title_start) in enumerate(positions):

        if line_start == -1:
            continue

        # La fin = le line_start de la section suivante trouvée
        end = len(text)
        for j in range(i + 1, len(positions)):
            next_line_start = positions[j][1]
            if next_line_start != -1 and next_line_start > line_start:
                end = next_line_start
                break

        # Extraire le contenu : de après le titre jusqu'à la fin
        content = text[line_start:end]
        first_newline = content.find("\n")
        if first_newline != -1:
            content = content[first_newline:].strip()
        else:
            content = ""

        result[section.upper()] = content

    return result