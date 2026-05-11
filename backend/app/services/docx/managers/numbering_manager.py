from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH


# =========================
# ROMAN NUMERALS
# =========================

def to_roman(num):
    romans = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100,  "C"), (90,  "XC"), (50,  "L"), (40,  "XL"),
        (10,   "X"), (9,   "IX"), (5,   "V"), (4,   "IV"),
        (1,    "I")
    ]
    result = ""
    for v, s in romans:
        while num >= v:
            result += s
            num -= v
    return result


# =========================
# PAGINATION
# =========================

def paginate(section, fmt, start):
    """
    Configure le footer d'une section avec numérotation de page.

    Args:
        section : objet section python-docx
        fmt     : "roman"  → chiffres romains minuscules (i, ii, iii...)
                  "arabic" → chiffres arabes (1, 2, 3...)
                  None     → pas de numéro (ex: page de garde)
        start   : numéro de départ
    """
    sectPr = section._sectPr

    # --- Footer : désactiver l'héritage de la section précédente ---
    footer = section.footer
    footer.is_linked_to_previous = False

    # --- Vider le footer existant proprement ---
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)

    # --- Pas de numéro pour cette section (ex: couverture) ---
    if fmt is None:
        return

    # --- Supprimer tout pgNumType existant avant d'en ajouter un ---
    # IMPORTANT : sans ce nettoyage, plusieurs appels à paginate()
    # accumulent des balises pgNumType → Word lit la dernière ou aucune,
    # ce qui donne fmt=None ou un mauvais format.
    for existing in sectPr.findall(qn('w:pgNumType')):
        sectPr.remove(existing)

    # --- Définir le format et le numéro de départ ---
    pg = OxmlElement('w:pgNumType')

    if fmt == "roman":
        pg.set(qn('w:fmt'), 'lowerRoman')   # i, ii, iii...
    elif fmt == "roman_upper":
        pg.set(qn('w:fmt'), 'upperRoman')   # I, II, III... (annexes)
    else:
        pg.set(qn('w:fmt'), 'decimal')      # 1, 2, 3...

    pg.set(qn('w:start'), str(start))
    sectPr.append(pg)

    # --- Créer le paragraphe de footer avec le champ PAGE ---
    p = footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT  # Charte : pagination en bas à droite

    run = p.add_run()

    # Champ PAGE : begin → instrText → end
    # Le champ fldChar est la façon standard Word d'insérer {PAGE}
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')

    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '

    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)