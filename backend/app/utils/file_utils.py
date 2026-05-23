"""
Utilitaires d'extraction de fichiers.
Remplace l'ancienne extraction destructive par une lecture structurelle complète.
"""

from docx import Document
from docx.oxml.ns import qn
from pypdf import PdfReader


def extract_text_from_docx(file_path: str) -> str:
    """
    Extrait le texte complet d'un DOCX en préservant paragraphes ET tableaux.
    Ancienne version : for paragraph in doc.paragraphs → perdait les tableaux.
    Nouvelle version : parcourt le corps XML complet.
    """
    doc = Document(file_path)
    text_parts = []

    for element in doc.element.body:
        tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag

        if tag == 'p':
            para_text = ''.join(
                node.text or ''
                for node in element.iter(qn('w:t'))
            )
            if para_text.strip():
                text_parts.append(para_text)

        elif tag == 'tbl':
            for row in element.iter(qn('w:tr')):
                row_cells = []
                for cell in row.iter(qn('w:tc')):
                    cell_text = ''.join(
                        node.text or ''
                        for node in cell.iter(qn('w:t'))
                    )
                    if cell_text.strip():
                        row_cells.append(cell_text.strip())
                if row_cells:
                    text_parts.append(' | '.join(row_cells))

    return '\n'.join(text_parts)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file."""
    reader = PdfReader(file_path)
    text = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text.append(page_text)
    return '\n'.join(text)


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from a TXT file."""
    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
        return f.read()


def extract_text(file_path: str) -> str:
    """
    Détecte le type de fichier et extrait le texte.
    Pour les DOCX, utilise l'extraction structurelle (préserve tableaux).
    """
    lower = file_path.lower()

    if lower.endswith('.docx'):
        return extract_text_from_docx(file_path)

    elif lower.endswith('.pdf'):
        return extract_text_from_pdf(file_path)

    elif lower.endswith('.txt'):
        return extract_text_from_txt(file_path)

    elif lower.endswith('.doc'):
        # Tentative de lecture .doc comme DOCX (approximation)
        try:
            return extract_text_from_docx(file_path)
        except Exception:
            raise ValueError("Format .doc non supporté. Convertir en .docx d'abord.")

    else:
        raise ValueError(f"Format non supporté : {file_path.split('.')[-1]}")
