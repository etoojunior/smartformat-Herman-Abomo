import re
from ...managers.style_manager import add_heading, add_para
from ...managers.numbering_manager import to_roman
from ...managers.content_manager import ContentManager
from ...managers.content_analyzer import ContentAnalyzer
from app.services.ai_service import ask_ai


DEFAULT_TITLES = {
    "introduction_generale": "INTRODUCTION GÉNÉRALE",
    "conclusion_generale": "CONCLUSION GÉNÉRALE, PERSPECTIVES ET RECOMMANDATIONS",
    "introduction": "INTRODUCTION",
    "conclusion": "CONCLUSION",
    "references_bibliographiques": "RÉFÉRENCES BIBLIOGRAPHIQUES",
    "revue_litterature": "REVUE DE LA LITTÉRATURE",
    "materiel_methodes": "MATÉRIEL ET MÉTHODES",
    "resultats_discussion": "RÉSULTATS ET DISCUSSION",
    "presentation_entreprise": "PRÉSENTATION DE L'ENTREPRISE",
    "difficultes_rencontrees": "DIFFICULTÉS RENCONTRÉES",
    "analyse_besoins": "ANALYSE DES BESOINS",
    "conception": "CONCEPTION",
    "realisation": "RÉALISATION",
    "tests_resultats": "TESTS ET RÉSULTATS",
}


NON_NUMBERED = {
    "introduction_generale",
    "conclusion_generale",
    "introduction",
    "conclusion",
    "developpement",
    "references_bibliographiques"
}


def _clean_line(text):
    return re.sub(
        r'[\u200b\u200c\u200d\u200e\u200f\u2028\u2029\u00a0\ufeff]',
        '',
        text.strip()
    )


def _is_subsection_3(line):
    line = _clean_line(line)
    return bool(re.match(r'^[\dIVXivx]+\.\d+\.\d+', line))


def _is_subsection_2(line):
    line = _clean_line(line)
    return bool(re.match(r'^[\dIVXivx]+\.\d+\b', line))


def _is_section_1(line):
    line = _clean_line(line)
    return bool(re.match(r'^[IVXivx]+\.\s+[A-Za-zÀ-ÿ]', line))


def _fix_section_numbering(line, roman):
    line = _clean_line(line)

    match = re.match(
        r'^([MDCLXVIivx\d]+)\.(\d+)(\.\d+)?\s*(.*)',
        line,
        re.IGNORECASE
    )

    if match:
        section_num = match.group(2)
        sub = match.group(3) or ""
        rest = match.group(4) or ""

        if sub:
            return f"{roman}.{section_num}{sub} {rest}"

        return f"{roman}.{section_num} {rest}"

    return line


def _fix_main_section(line, roman):
    line = _clean_line(line)

    match = re.match(r'^([IVXivx]+)\.\s+(.*)', line)

    if match:
        rest = match.group(2)
        return f"{roman}. {rest.strip().upper()}"

    return line


def _inject_implicit_blocks(txt, analysis):

    try:
        generated_blocks = []

        for fig in analysis.get("figures", []):
            caption = fig.get("caption", "").strip()

            if caption:
                generated_blocks.append(
                    f"[FIGURE]\ncaption={caption}"
                )

        for tab in analysis.get("tableaux", []):
            caption = tab.get("caption", "").strip()

            if caption:
                generated_blocks.append(
                    f"[TABLE]\ncaption={caption}\n"
                    "data=Indicateur|Valeur|Observation\n"
                    "Disponibilité|95%|Très satisfaisant\n"
                    "Performance|89%|Stable\n"
                    "Sécurité|92%|Conforme"
                )

        for img in analysis.get("images", []):
            caption = img.get("caption", "").strip()
            src = img.get("src", "").strip()

            block = "[IMAGE]"

            if caption:
                block += f"\ncaption={caption}"

            if src:
                block += f"\nsrc={src}"

            generated_blocks.append(block)

        if generated_blocks:
            txt += "\n\n" + "\n\n".join(generated_blocks)

        return txt

    except Exception as e:
        print(f"⚠️ Erreur _inject_implicit_blocks: {e}")
        return txt


def build_body(
    doc,
    content,
    doc_type="memoire",
    custom_titles=None,
    ordered_keys=None
):

    titles = dict(DEFAULT_TITLES)

    if custom_titles:
        titles.update(custom_titles)

    # Ordre sécurisé
    if ordered_keys:
        all_keys = [k for k in ordered_keys if k in content]
        all_keys += [k for k in content.keys() if k not in all_keys]
    else:
        all_keys = list(content.keys())

    chapter_num = 1

    cm = ContentManager()
    cm.analyzer = ContentAnalyzer(ai_service=ask_ai)

    for key in all_keys:

        txt = str(content.get(key, "") or "").strip()

        normalized_key = key.strip().lower().replace(" ", "_")

        is_non_numbered = (
            normalized_key in NON_NUMBERED
            or doc_type in ("expose", "demande")
        )

        # =================================================
        # TITRE PRINCIPAL
        # =================================================

        if key != "developpement":

            if is_non_numbered:

                title = titles.get(
                    key,
                    key.replace("_", " ").upper()
                )

            else:

                roman = to_roman(chapter_num)

                title = titles.get(
                    key,
                    key.replace("_", " ").upper()
                )

                if doc_type not in ("expose", "demande"):
                    title = f"CHAPITRE {roman} : {title}"
                    chapter_num += 1

            add_heading(doc, title, level=1)
            cm.set_last_heading(title)

        # =================================================
        # ANALYSE IA
        # =================================================

        if txt and cm.analyzer.ai:

            try:
                analysis = cm.analyzer.analyze(txt, title)

                has_content = (
                    analysis.get("figures")
                    or analysis.get("tableaux")
                    or analysis.get("images")
                )

                if has_content:

                    print(
                        f"   📊 [{key}] "
                        f"{len(analysis.get('figures', []))} figure(s), "
                        f"{len(analysis.get('tableaux', []))} tableau(x), "
                        f"{len(analysis.get('images', []))} image(s) détectés"
                    )

                    txt = _inject_implicit_blocks(txt, analysis)

                else:
                    print(f"   ℹ️ [{key}] Aucun élément implicite détecté")

            except Exception as e:
                print(f"⚠️ Analyse ignorée pour [{key}] : {e}")

        # =================================================
        # SECTION VIDE
        # =================================================

        if not txt:

            if not is_non_numbered and key != "developpement":
                add_para(doc, "[Contenu à rédiger]")

        else:

            roman_for_fix = to_roman(max(chapter_num - 1, 1))

            lines = txt.split("\n")
            i = 0

            while i < len(lines):

                line = lines[i].strip()

                if not line:
                    i += 1
                    continue

                # =========================================
                # TABLE
                # =========================================

                # CORRECTION : [TABLEAU] alias → [TABLE]
                if "[TABLEAU]" in line:
                    line = line.replace("[TABLEAU]", "[TABLE]", 1)

                if "[TABLE]" in line:

                    block = line
                    i += 1

                    while i < len(lines):

                        next_line = lines[i].strip()

                        if (
                            next_line.startswith("caption=")
                            or next_line.startswith("data=")
                            or (
                                next_line
                                and not next_line.startswith("[")
                                and not _is_section_1(next_line)
                                and not _is_subsection_2(next_line)
                                and not _is_subsection_3(next_line)
                            )
                        ):
                            block += "\n" + next_line
                            i += 1

                        else:
                            break

                    if cm.needs_landscape(block):

                        cm.get_table_manager().create_landscape_section(doc)
                        cm.add_content(doc, block)
                        cm.get_table_manager().create_portrait_section(doc)

                    else:
                        cm.add_content(doc, block)

                    continue

                # =========================================
                # FIGURE
                # =========================================

                if "[FIGURE]" in line:

                    block = line
                    i += 1

                    while i < len(lines):

                        next_line = lines[i].strip()

                        if (
                            next_line.startswith("caption=")
                            or next_line.startswith("src=")
                        ):
                            block += "\n" + next_line
                            i += 1

                        else:
                            break

                    cm.add_content(doc, block)
                    continue

                # =========================================
                # IMAGE
                # =========================================

                if "[IMAGE]" in line:

                    images_block = []

                    while i < len(lines) and "[IMAGE]" in lines[i]:

                        img_block = lines[i].strip()
                        i += 1

                        while i < len(lines):

                            next_line = lines[i].strip()

                            if (
                                next_line.startswith("src=")
                                or next_line.startswith("caption=")
                            ):
                                img_block += "\n" + next_line
                                i += 1

                            else:
                                break

                        images_block.append(img_block)

                    if len(images_block) > 1:

                        cm.add_image_gallery(
                            doc,
                            images_block,
                            annex_title=cm.last_heading
                        )

                    else:
                        cm.add_content(doc, images_block[0])

                    continue

                # =========================================
                # HEADINGS
                # =========================================

                if _is_subsection_3(line):

                    if not is_non_numbered:
                        line = _fix_section_numbering(
                            line,
                            roman_for_fix
                        )

                    add_heading(doc, line, level=3)
                    cm.set_last_heading(line)

                elif _is_subsection_2(line):

                    if not is_non_numbered:
                        line = _fix_section_numbering(
                            line,
                            roman_for_fix
                        )

                    add_heading(doc, line, level=2)
                    cm.set_last_heading(line)

                elif _is_section_1(line):

                    if not is_non_numbered:
                        line = _fix_main_section(
                            line,
                            roman_for_fix
                        )

                    add_heading(doc, line.upper(), level=1)
                    cm.set_last_heading(line)

                else:
                    cm.add_content(doc, line)

                i += 1

        # =================================================
        # PAGINATION
        # =================================================

        if doc_type == "expose":

            if key == "introduction":
                doc.add_page_break()

            if (
                key == "developpement"
                and "conclusion" in all_keys
            ):
                doc.add_page_break()

            if (
                key == "conclusion"
                and "references_bibliographiques" in all_keys
            ):
                doc.add_page_break()

        else:

            if key != all_keys[-1]:
                doc.add_page_break()