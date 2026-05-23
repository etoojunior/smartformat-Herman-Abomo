from typing import List


def split_text_into_chunks(
    text: str,
    max_chars: int = 3500,
    overlap_paragraphs: int = 1
) -> List[str]:
    """
    Découpe intelligemment un texte long
    sans casser brutalement les paragraphes.
    """

    clean_text = text.strip()

    if len(clean_text) <= max_chars:
        return [clean_text]

    paragraphs = clean_text.split("\n")

    chunks = []

    current_chunk = []

    current_size = 0

    for paragraph in paragraphs:

        paragraph = paragraph.strip()

        if not paragraph:
            continue

        paragraph_size = len(paragraph)

        if (
            current_size + paragraph_size
            > max_chars
        ):

            chunks.append(
                "\n\n".join(current_chunk)
            )

            overlap = (
                current_chunk[
                    -overlap_paragraphs:
                ]
                if len(current_chunk)
                >= overlap_paragraphs
                else current_chunk
            )

            current_chunk = overlap + [paragraph]

            current_size = sum(
                len(p)
                for p in current_chunk
            )

        else:

            current_chunk.append(paragraph)

            current_size += paragraph_size

    if current_chunk:

        chunks.append(
            "\n\n".join(current_chunk)
        )

    return chunks