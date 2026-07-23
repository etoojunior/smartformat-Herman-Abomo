from typing import List
import re


def _split_long_paragraph(paragraph: str, max_chars: int) -> List[str]:
    """Découpe un paragraphe énorme par phrases, puis par caractères si nécessaire."""
    paragraph = paragraph.strip()
    if len(paragraph) <= max_chars:
        return [paragraph]

    sentences = re.split(r'(?<=[.!?。؟])\s+', paragraph)
    chunks: List[str] = []
    current: List[str] = []
    size = 0

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(sentence) > max_chars:
            if current:
                chunks.append(' '.join(current).strip())
                current, size = [], 0
            for i in range(0, len(sentence), max_chars):
                chunks.append(sentence[i:i + max_chars].strip())
            continue

        if size + len(sentence) + 1 > max_chars and current:
            chunks.append(' '.join(current).strip())
            current = [sentence]
            size = len(sentence)
        else:
            current.append(sentence)
            size += len(sentence) + 1

    if current:
        chunks.append(' '.join(current).strip())

    return [c for c in chunks if c]


def split_text_into_chunks(
    text: str,
    max_chars: int = 3500,
    overlap_paragraphs: int = 1,
) -> List[str]:
    """
    Découpe intelligemment un texte long sans casser les paragraphes,
    tout en sécurisant les paragraphes trop grands.
    """
    clean_text = (text or '').strip()

    if not clean_text:
        return []

    if len(clean_text) <= max_chars:
        return [clean_text]

    paragraphs: List[str] = []
    for raw in clean_text.split('\n'):
        raw = raw.strip()
        if not raw:
            continue
        paragraphs.extend(_split_long_paragraph(raw, max_chars))

    chunks: List[str] = []
    current_chunk: List[str] = []
    current_size = 0

    for paragraph in paragraphs:
        paragraph_size = len(paragraph)

        if current_chunk and current_size + paragraph_size > max_chars:
            chunks.append('\n\n'.join(current_chunk))
            overlap = current_chunk[-overlap_paragraphs:] if overlap_paragraphs > 0 else []
            current_chunk = overlap + [paragraph]
            current_size = sum(len(p) for p in current_chunk)
        else:
            current_chunk.append(paragraph)
            current_size += paragraph_size

    if current_chunk:
        chunks.append('\n\n'.join(current_chunk))

    return [c for c in chunks if c.strip()]
