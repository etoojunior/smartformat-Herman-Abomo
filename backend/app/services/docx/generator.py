from docx import Document

from .builder import DocumentBuilder


def generate_docx(data, path="output.docx"):
    """
    Génère un document Word SmartFormat avec la charte du type choisi.

    Règle fondamentale :
    - SmartFormat reconstruit la mise en page finale (cover, charte, styles,
      sommaire, pagination, sections) ;
    - le DOCX source sert uniquement de banque d'objets natifs difficiles
      (tableaux Word, images, figures, objets OLE/Excel exposés par Word),
      via source_file_path transmis au builder.

    On n'utilise plus le mode "native preserve" complet, car il préserve aussi
    les anciens sommaires, headers, pieds de page et styles source, ce qui casse
    l'objectif de l'application.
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
