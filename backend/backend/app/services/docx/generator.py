from docx import Document
from .managers.style_manager import set_style
from .builder import DocumentBuilder
from .managers.toc_manager import force_update

import os

try:
    import win32com.client
    WORD_AVAILABLE = True
except:
    WORD_AVAILABLE = False


# =========================
# UPDATE WORD (COM)
# =========================

def update_word(path):
    if not WORD_AVAILABLE:
        return

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False

    doc = word.Documents.Open(os.path.abspath(path))

    doc.Fields.Update()

    for t in doc.TablesOfContents:
        t.Update()

    doc.Save()
    doc.Close()
    word.Quit()


# =========================
# MAIN GENERATOR
# =========================

def generate_docx(data, path="output.docx"):
    doc = Document()

    set_style(doc)

    builder = DocumentBuilder(doc, data)
    builder.build()

    # 🔥 force Word to update fields
    force_update(doc)

    # save first
    doc.save(path)

    # 🔥 then update with Word (important)
    update_word(path)

    return path