from docx import Document
from pypdf import PdfReader


def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text from a DOCX file
    """
    doc = Document(file_path)
    text = []

    for paragraph in doc.paragraphs:
        text.append(paragraph.text)

    return "\n".join(text)


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file
    """
    reader = PdfReader(file_path)
    text = []

    for page in reader.pages:
        text.append(page.extract_text())

    return "\n".join(text)


def extract_text_from_txt(file_path: str) -> str:
    """
    Extract text from a TXT file
    """
    with open(file_path, "r", encoding="utf-8") as file:
        return file.read()


def extract_text(file_path: str) -> str:
    """
    Detect file type and extract text
    """

    if file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)

    elif file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)

    elif file_path.endswith(".txt"):
        return extract_text_from_txt(file_path)

    else:
        raise ValueError("Unsupported file format")