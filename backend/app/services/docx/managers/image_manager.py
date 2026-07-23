"""Gestionnaire d'images : insertion fidèle sans redimensionnement.

Règle SmartFormat finale : les images/figures provenant du document source
sont réinsérées avec les dimensions Word d'origine. Le moteur ne recadre pas,
ne compresse pas et ne réduit plus automatiquement les images.
"""

from pathlib import Path
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image as PILImage


class ImageManager:
    # Constantes conservées pour compatibilité avec d'anciens appels, mais elles
    # ne sont plus utilisées pour redimensionner les images source.
    MAX_WIDTH_CM = None
    MAX_HEIGHT_CM = None
    WIDE_MAX_WIDTH_CM = None
    WIDE_MAX_HEIGHT_CM = None
    MAX_PER_ROW = 3
    GALLERY_WIDTH_CM = 16.0

    def _to_float(self, value):
        try:
            if value is None:
                return 0.0
            return float(str(value).replace(',', '.').strip())
        except Exception:
            return 0.0

    def _natural_size_cm(self, src):
        """Taille naturelle seulement si la taille Word source est absente."""
        try:
            with PILImage.open(src) as img:
                img_w, img_h = img.size
                dpi = img.info.get('dpi', (96, 96))
            dpi_x = float(dpi[0] or 96)
            dpi_y = float(dpi[1] or 96)
            return img_w / dpi_x * 2.54, img_h / dpi_y * 2.54
        except Exception:
            return 0.0, 0.0

    def insert_image(self, doc, src, original_width_cm=None, original_height_cm=None, orientation="portrait"):
        """Insère une image sans modifier ses dimensions.

        Priorité : dimensions affichées dans le Word source
        (`original_width_cm`, `original_height_cm`). Si elles sont absentes,
        insertion à la taille naturelle du fichier image. Aucun ajustement à la
        page n'est effectué, y compris en annexe.
        """
        if not src or not Path(src).exists():
            return False

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = 0
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_together = True
        run = p.add_run()

        try:
            target_w = self._to_float(original_width_cm)
            target_h = self._to_float(original_height_cm)

            if target_w <= 0 or target_h <= 0:
                natural_w, natural_h = self._natural_size_cm(src)
                if target_w <= 0:
                    target_w = natural_w
                if target_h <= 0:
                    target_h = natural_h

            # Dimension source complète : on force largeur ET hauteur pour garder
            # exactement l'échelle Word, même si l'image avait été déformée.
            if target_w > 0 and target_h > 0:
                run.add_picture(src, width=Cm(target_w), height=Cm(target_h))
            elif target_w > 0:
                run.add_picture(src, width=Cm(target_w))
            elif target_h > 0:
                run.add_picture(src, height=Cm(target_h))
            else:
                run.add_picture(src)
            return True
        except Exception:
            return False

    def arrange_annex_gallery(self, doc, images):
        """Compatibilité ancienne.

        Les galeries d'annexe ne doivent plus redimensionner les images. On les
        insère donc une par une avec leurs dimensions source quand elles sont
        fournies dans le dictionnaire.
        """
        if not images:
            return 0
        inserted = 0
        for img_data in images:
            src = img_data.get('src', '') if isinstance(img_data, dict) else ''
            if src and Path(src).exists():
                ok = self.insert_image(
                    doc,
                    src,
                    original_width_cm=(img_data.get('original_width_cm') or img_data.get('width_cm')) if isinstance(img_data, dict) else None,
                    original_height_cm=(img_data.get('original_height_cm') or img_data.get('height_cm')) if isinstance(img_data, dict) else None,
                )
                inserted += 1 if ok else 0
        return inserted

    def _remove_table_borders(self, table):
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
