from docx import Document
from .builder import DocumentBuilder


def generate_docx(data, path="output.docx"):
    """
    Génère un document Word académique.
    Compatible FastAPI / Linux / Docker.
    """

    doc = Document()

    builder = DocumentBuilder(doc, data)
    builder.build()

    doc.save(path)

    return path