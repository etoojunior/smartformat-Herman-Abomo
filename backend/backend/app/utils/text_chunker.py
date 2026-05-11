# text_chunk.py

from typing import List


def split_text_into_chunks(text: str, chunk_size: int = 2000, overlap: int = 200) -> List[str]:
    """
    Découpe un texte long en plusieurs morceaux (chunks).

    Parameters
    ----------
    text : str
        Texte complet à découper.

    chunk_size : int
        Taille maximale d'un chunk.

    overlap : int
        Nombre de caractères partagés entre deux chunks
        pour éviter la perte de contexte.

    Returns
    -------
    List[str]
        Liste de chunks.
    """

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks