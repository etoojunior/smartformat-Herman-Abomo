from docx.shared import Pt, RGBColor

def set_style(doc):
    # NORMAL
    normal = doc.styles['Normal']
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)

    # HEADING 1
    h1 = doc.styles['Heading 1']
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor(0, 0, 0)

    # HEADING 2
    h2 = doc.styles['Heading 2']
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(13)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0, 0, 0)

    # HEADING 3
    h3 = doc.styles['Heading 3']
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.color.rgb = RGBColor(0, 0, 0)