def rebuild_document(sections_content: dict) -> str:
    """
    Reconstruit un document complet à partir des sections améliorées.
    """

    document = ""

    for section_title, content in sections_content.items():

        # Nettoyage du titre
        title = section_title.upper()

        document += f"{title}\n\n"
        document += f"{content.strip()}\n\n"

    return document.strip()