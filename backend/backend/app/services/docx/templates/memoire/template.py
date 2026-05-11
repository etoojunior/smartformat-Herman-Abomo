import re
from ...managers.section_manager import add_heading, add_para
from ...managers.numbering_manager import to_roman


def add_main_content(doc, content):
    chapters = [
        "introduction_generale",
        "revue_litterature",
        "materiel_methodes",
        "resultats_discussion",
        "conclusion_generale"
    ]

    i = 1
    for ch in chapters:

        title = f"CHAPITRE {to_roman(i)} : {ch.replace('_',' ').upper()}"
        add_heading(doc, title, 1)

        txt = content.get(ch, "")

        for line in txt.split("\n"):
            line = line.strip()

            if not line:
                continue

            if re.match(r"^\d+\.\d+\.\d+", line):
                add_heading(doc, line, 3)
            elif re.match(r"^\d+\.\d+", line):
                add_heading(doc, line, 2)
            else:
                add_para(doc, line)

        i += 1
        doc.add_page_break()