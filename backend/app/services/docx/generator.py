from docx import Document

from .builder import DocumentBuilder


def generate_docx(data, path="output.docx"):
    """
    Génère un document Word académique.
    Compatible FastAPI / Linux / Docker.
    """

    if not isinstance(data, dict):
        raise ValueError("data must be a dictionary")

    if not path or not isinstance(path, str):
        path = "output.docx"

    doc = Document()

    builder = DocumentBuilder(doc, data)

    builder.build()

    doc.save(path)

    return path