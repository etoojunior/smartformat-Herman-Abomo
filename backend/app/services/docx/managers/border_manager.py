from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def add_page_border(doc):
    """
    Ajoute une bordure de page UNIQUEMENT sur la première page
    de la première section (cover).
    Supprime TOUTE bordure héritée sur les sections suivantes.
    """

    # 🔥 1. Supprimer bordures sur TOUTES les sections
    for section in doc.sections:
        sectPr = section._sectPr
        for child in sectPr.findall(qn('w:pgBorders')):
            sectPr.remove(child)

    # 🔥 2. Ajouter bordure UNIQUEMENT sur la cover (section 0)
    section = doc.sections[0]
    sectPr = section._sectPr

    pgBorders = OxmlElement('w:pgBorders')
    pgBorders.set(qn('w:display'), 'firstPage')
    pgBorders.set(qn('w:offsetFrom'), 'page')

    for side in ['top', 'left', 'bottom', 'right']:
        border = OxmlElement(f'w:{side}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '28')
        border.set(qn('w:space'), '24')
        border.set(qn('w:color'), '1F4E79')
        pgBorders.append(border)

    sectPr.append(pgBorders)


def remove_borders_from_last_section(doc):
    """
    À appeler après chaque add_section() pour nettoyer
    l'héritage de pgBorders sur la nouvelle section.
    """
    sectPr = doc.sections[-1]._sectPr
    for child in sectPr.findall(qn('w:pgBorders')):
        sectPr.remove(child)