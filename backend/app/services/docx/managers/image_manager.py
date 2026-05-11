"""
Gestionnaire d'images : redimensionnement, centrage, disposition en grille.
"""

from pathlib import Path
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image as PILImage


class ImageManager:
    
    MAX_WIDTH_CM = 14.0
    MAX_HEIGHT_CM = 12.0
    MAX_PER_ROW = 3
    GALLERY_WIDTH_CM = 16.0
    
    def __init__(self):
        pass
    
    def insert_image(self, doc, src):
        """Insère une image centrée avec redimensionnement."""
        if not src or not Path(src).exists():
            p = doc.add_paragraph(f"[Image non trouvée : {src}]")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            return False
        
        max_w = Cm(self.MAX_WIDTH_CM)
        max_h = Cm(self.MAX_HEIGHT_CM)
        
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        
        try:
            with PILImage.open(src) as img:
                img_w, img_h = img.size
            
            if img_w >= img_h:
                run.add_picture(src, width=max_w)
            else:
                run.add_picture(src, height=max_h)
            return True
        except Exception:
            return False
    
    def arrange_annex_gallery(self, doc, images):
        """
        Dispose les images d'une annexe en grille (max 3 par ligne).
        Images agrandies pour remplir la page.
        """
        if not images:
            return 0
        
        n = len(images)
        cols = min(n, self.MAX_PER_ROW)
        rows = (n + cols - 1) // cols
        
        table = doc.add_table(rows=rows, cols=cols)
        self._remove_table_borders(table)
        table.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        cell_w = Cm(self.GALLERY_WIDTH_CM / cols)
        
        img_idx = 0
        for row in range(rows):
            for col in range(cols):
                cell = table.rows[row].cells[col]
                
                if img_idx < n:
                    img_data = images[img_idx]
                    src = img_data.get("src", "")
                    
                    for p in cell.paragraphs:
                        if not p.text.strip():
                            p._element.getparent().remove(p._element)
                    
                    if src and Path(src).exists():
                        p = cell.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        run = p.add_run()
                        try:
                            run.add_picture(src, width=cell_w)
                        except:
                            pass
                    
                    img_idx += 1
        
        return n
    
    def _remove_table_borders(self, table):
        """Supprime les bordures du tableau (grille invisible)."""
        tbl = table._tbl
        tblPr = tbl.find(qn('w:tblPr'))
        if tblPr is None:
            tblPr = OxmlElement('w:tblPr')
            tbl.insert(0, tblPr)
        tblBorders = OxmlElement('w:tblBorders')
        for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            border = OxmlElement(f'w:{border_name}')
            border.set(qn('w:val'), 'none')
            tblBorders.append(border)
        tblPr.append(tblBorders)