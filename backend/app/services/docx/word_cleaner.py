"""Nettoyage final DOCX.

Objectif : garder le message Word normal de mise à jour des champs, mais éviter
le message « contenu illisible » causé par des identifiants d'objets dupliqués
ou par des références manifestement cassées dans les XML Word.
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path


_XML_PARTS_RE = re.compile(r"^word/.*\.xml$")


def _sanitize_ids(xml: str) -> str:
    """Rend uniques les identifiants d'objets/dessins les plus sensibles.

    On ne touche pas aux bookmarks w:bookmarkStart / w:bookmarkEnd, car ils
    doivent rester appairés. On cible seulement les identifiants d'images,
    drawings et formes qui provoquent souvent une réparation Word quand ils
    sont dupliqués après une copie native.
    """
    counter = 900000

    def next_num() -> str:
        nonlocal counter
        counter += 1
        return str(counter)

    def next_hex() -> str:
        nonlocal counter
        counter += 1
        return f"{counter:08X}"[-8:]

    def replace_num(match: re.Match) -> str:
        return match.group(1) + next_num() + match.group(2)

    xml = re.sub(r'(<wp:docPr\b[^>]*\bid=")[^"]+(")', replace_num, xml)
    xml = re.sub(r'(<pic:cNvPr\b[^>]*\bid=")[^"]+(")', replace_num, xml)

    def replace_hex(match: re.Match) -> str:
        return f'{match.group(1)}="{next_hex()}"'

    xml = re.sub(
        r'\b(wp14:anchorId|wp14:editId|w14:paraId|w14:textId)="[^"]+"',
        replace_hex,
        xml,
    )
    return xml


def clean_docx_package(path: str | os.PathLike) -> None:
    """Réécrit le DOCX en nettoyant les XML, sans changer le rendu voulu."""
    path = Path(path)
    if not path.exists() or path.suffix.lower() != ".docx":
        return

    tmp_fd, tmp_name = tempfile.mkstemp(suffix=".docx")
    os.close(tmp_fd)
    tmp_path = Path(tmp_name)

    try:
        with zipfile.ZipFile(path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if _XML_PARTS_RE.match(item.filename):
                    try:
                        text = data.decode("utf-8")
                        text = _sanitize_ids(text)
                        data = text.encode("utf-8")
                    except Exception:
                        pass
                zout.writestr(item, data)
        shutil.move(str(tmp_path), str(path))
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass
