"""Gestion conservatrice des sections.

Ce module reste compatible avec les anciens imports mais ne crée plus de
chapitres fixes ni de placeholder [Contenu à rédiger].
"""

from .style_manager import add_heading, add_para


def add_main_content(doc, content, ordered_keys=None, doc_type="memoire", custom_titles=None, **kwargs):
    """Compatibilité : délègue au body_builder conservateur."""
    from app.services.docx.templates.shared.body_builder import build_body

    return build_body(
        doc,
        content,
        doc_type=doc_type,
        ordered_keys=ordered_keys,
        custom_titles=custom_titles,
        source_file_path=kwargs.get("source_file_path"),
    )
