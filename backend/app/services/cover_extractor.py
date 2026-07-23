"""
Extraction des informations de couverture.
Règle SmartFormat : extraction prudente, aucune invention.
- déterministe d'abord pour les champs évidents de la charte faculté ;
- IA Groq en complément seulement ;
- les champs trouvés localement ne sont pas écrasés par une valeur vide.
"""

from app.services.ai_service import ask_ai
from app.chartes.forms import FORMS
import json
import re


def _clean(value):
    if value is None:
        return None
    value = re.sub(r"\s+", " ", str(value)).strip(" :-–—\t\n\r")
    return value or None


def _first_match(patterns, text, flags=re.I):
    for pattern in patterns:
        m = re.search(pattern, text, flags)
        if m:
            return _clean(m.group(1))
    return None


_INSTITUTIONAL_COVER_WORDS = re.compile(
    r"(r[ée]publique|republic|paix|peace|minist[èe]re|ministry|universit[ée]|university|facult[ée]|faculty|bp\b|p\.o\.|t[ée]l|enseignement|higher education|th[èe]me|theme|rapport|m[ée]moire|expos[ée]|par$|sous la direction|encadreur|fili[èe]re|niveau|ann[ée]e)",
    re.I,
)


def _plausible_standalone_department(line: str) -> bool:
    line = _clean(line) or ""
    if not line or len(line) < 3 or len(line) > 90:
        return False
    if ":" in line or _INSTITUTIONAL_COVER_WORDS.search(line):
        return False
    if line.count(".") > 1:
        return False
    # La plupart des départements isolés sont courts et en majuscules.
    letters = [c for c in line if c.isalpha()]
    if not letters:
        return False
    uppercase_ratio = sum(1 for c in letters if c.isupper()) / max(len(letters), 1)
    if uppercase_ratio < 0.55:
        return False
    return True


def _infer_department_near_marker(text: str, marker_pattern: str):
    lines = [_clean(l) or "" for l in str(text or "").splitlines()]
    lines = [l for l in lines if l]
    marker_re = re.compile(marker_pattern, re.I)
    for i, line in enumerate(lines[:45]):
        if marker_re.search(line):
            # Cherche d'abord les 4 lignes juste au-dessus du type de document.
            for j in range(i - 1, max(-1, i - 6), -1):
                if _plausible_standalone_department(lines[j]):
                    return lines[j]
    return None


def _infer_memoire_department(text: str):
    lines = [_clean(l) or "" for l in str(text or "").splitlines()]
    lines = [l for l in lines if l]
    # Dans plusieurs mémoires, le département est une ligne isolée juste avant le thème.
    for i, line in enumerate(lines[:45]):
        if re.search(r"(production|th[èe]me|sujet|titre|m[ée]moire)", line, re.I):
            for j in range(i - 1, max(-1, i - 7), -1):
                if _plausible_standalone_department(lines[j]):
                    return lines[j]
    return None


BAD_CONTEXT_RE = re.compile(r"\b(introduction|conclusion|chapitre|sommaire|table des mati[eè]res|bibliographie|r[eé]f[eé]rences|annexe)\b", re.I)


def _has_bad_context(value: str) -> bool:
    value = str(value or "")
    return bool(BAD_CONTEXT_RE.search(value))


def _too_long(value: str, limit: int) -> bool:
    return len(str(value or "").strip()) > limit


def _looks_like_period(value: str) -> bool:
    v = str(value or "").strip()
    if not v or _too_long(v, 85) or _has_bad_context(v):
        return False
    months = r"janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre"
    patterns = [
        rf"\bdu\s+\d{{1,2}}\s+(?:{months})\s+(?:20\d{{2}})?\s+au\s+\d{{1,2}}\s+(?:{months})\s+20\d{{2}}\b",
        rf"\b(?:{months})\s*(?:-|–|—|a|à)\s*(?:{months})\s+20\d{{2}}\b",
        r"\b\d{1,2}/\d{1,2}/20\d{2}\s*(?:-|–|—|au|a|à)\s*\d{1,2}/\d{1,2}/20\d{2}\b",
        r"\b20\d{2}\s*[-/]\s*20\d{2}\b",
    ]
    return any(re.search(p, v, re.I) for p in patterns)


def _looks_like_person_or_short_label(value: str, limit=120) -> bool:
    v = str(value or "").strip()
    if not v or _too_long(v, limit) or _has_bad_context(v):
        return False
    if v.count(".") > 3 or len(v.split()) > 14:
        return False
    return True


def _sanitize_field_value(name: str, value, doc_type: str = ""):
    """Validation prudente : si douteux, on laisse vide pour que le user complète."""
    if value in (None, "", [], {}):
        return None
    if isinstance(value, list):
        cleaned = []
        for item in value:
            if not isinstance(item, dict):
                continue
            nom = _clean(item.get("nom") or item.get("name") or item.get("etudiant")) or ""
            matricule = _clean(item.get("matricule")) or ""
            filiere = _clean(item.get("filiere") or item.get("filière")) or ""
            if nom and _looks_like_person_or_short_label(nom, 90):
                cleaned.append({"nom": nom, "matricule": matricule[:30], "filiere": filiere[:40]})
        return cleaned or None
    v = _clean(value)
    if not v:
        return None
    # Les marqueurs internes du parser ne doivent jamais se retrouver sur les
    # pages de garde (ex. "DÉPARTEMENT DE [TABLEAU]").
    if re.search(r"\[(?:TABLEAU|TABLE|IMAGE|FIGURE|OBJECT|H[123]|SECTION_TITLE)\]|\b(?:caption|ref|data|src|xml_b64)\s*=", v, re.I):
        return None
    lname = str(name or "").lower()
    if lname in {"periode", "période"}:
        return v if _looks_like_period(v) else None
    if lname in {"theme", "thème", "titre", "sujet"}:
        if _too_long(v, 260) or v.count(".") >= 3 or _has_bad_context(v):
            return None
        return v
    if lname in {"entreprise", "entreprise_accueil", "structure_accueil", "lieu_stage", "lieu"}:
        if _too_long(v, 120) or v.count(".") >= 2 or _has_bad_context(v):
            return None
        return v
    if "encadreur" in lname or lname in {"enseignant", "professeur", "etudiant", "auteur", "nom_complet", "co_encadreur"}:
        return v if _looks_like_person_or_short_label(v, 120) else None
    if "grade" in lname:
        return v if _looks_like_person_or_short_label(v, 80) else None
    if lname in {"filiere", "filière", "niveau", "ue", "module", "groupe", "matricule", "annee_academique", "annee_universitaire"}:
        if _too_long(v, 100) or _has_bad_context(v):
            return None
        return v
    if _too_long(v, 180) or _has_bad_context(v):
        return None
    return v


def _sanitize_meta(meta: dict, doc_type: str) -> dict:
    out = {}
    for k, v in dict(meta or {}).items():
        safe = _sanitize_field_value(k, v, doc_type)
        if safe not in (None, "", [], {}):
            out[k] = safe
    return out

def _extract_members_from_cover(text):
    lines = [re.sub(r"\s+", " ", l).strip() for l in str(text or "").splitlines() if l.strip()]
    members = []
    in_block = False

    stop_re = re.compile(r"^(enseignant|encadreur|année|annee|ue\s*:|th[eè]me\s*:|introduction|sommaire)\b", re.I)
    skip_re = re.compile(r"^(membres du groupe|noms? et pr[eé]noms?|matricule|fili[eè]re|groupe|[-–—*_]+)$", re.I)
    matricule_re = re.compile(r"\b([0-9]{2,4}[A-Z0-9]{2,12})\b", re.I)

    for line in lines:
        low = line.lower()
        if "membres du groupe" in low or "membre du groupe" in low:
            in_block = True
            continue
        if not in_block:
            continue
        if stop_re.match(line):
            break
        if line.startswith("[TABLE") or skip_re.match(line) or skip_re.search(line):
            continue

        if "|" in line:
            cells = [c.strip() for c in line.split("|") if c.strip()]
            if len(cells) >= 2 and not skip_re.search(" ".join(cells)):
                nom = cells[0]
                matricule = cells[1] if len(cells) >= 2 else ""
                filiere = cells[2] if len(cells) >= 3 else ""
            else:
                continue
        else:
            m = matricule_re.search(line)
            if m:
                matricule = m.group(1).strip()
                before = line[:m.start()].strip(" :-–—|")
                after = line[m.end():].strip(" :-–—|")
                filiere = after.split()[0] if after else ""
                nom = before
            else:
                parts = line.split()
                if len(parts) < 2:
                    continue
                nom, matricule, filiere = line, "", ""

        nom = _clean(nom) or ""
        matricule = _clean(matricule) or ""
        filiere = _clean(filiere) or ""

        # Éviter de prendre des intitulés de colonnes comme membres.
        if nom and not skip_re.search(nom):
            members.append({"nom": nom, "matricule": matricule, "filiere": filiere})

    # Déduplication prudente.
    unique = []
    seen = set()
    for m in members:
        key = (m.get("nom", "").lower(), m.get("matricule", "").lower())
        if key in seen:
            continue
        seen.add(key)
        unique.append(m)
    return unique


def _deterministic_extract(text: str, doc_type: str) -> dict:
    source = str(text or "")
    preview = source[:3500]
    footer_scan = source[-1200:] if len(source) > 1200 else source
    cover_scan = preview + "\n" + footer_scan
    out = {}

    out["annee_academique"] = _first_match([
        r"Ann[ée]e\s+Acad[ée]mique\s*[:：]\s*([^\n]+)",
        r"Ann[ée]e\s+Universitaire\s*[:：]\s*([^\n]+)",
        r"\b(20\d{2}\s*[-/]\s*20\d{2})\b",
    ], cover_scan)

    out["theme"] = _first_match([
        r"TH[ÈE]ME\s*[:：]\s*([^\n]+)",
        r"TH[ÈE]ME\s+DE\s+STAGE\s*[:：]\s*([^\n]+)",
        r"SUJET\s*[:：]\s*([^\n]+)",
        r"TITRE\s*[:：]\s*([^\n]+)",
    ], preview)

    if doc_type == "expose":
        out["departement"] = _first_match([r"(D[ÉE]PARTEMENT\s+[^\n]+)", r"(DEPARTMENT\s+OF\s+[^\n]+)"], preview)
        if not out.get("departement"):
            out["departement"] = _infer_department_near_marker(preview, r"EXPOS[ÉE]")
        out["niveau"] = _first_match([r"Niveau\s*[:：]\s*([^\n]+)", r"Classe\s*[:：]\s*([^\n]+)", r"\b(Licence\s*[123]|Master\s*[12])\b"], preview)
        out["ue"] = _first_match([r"\bUE\s*[:：]\s*([^\n]+)", r"Mati[èe]re\s*[:：]\s*([^\n]+)", r"MODULE\s*[:：]\s*([^\n]+)"], preview)
        out["enseignant"] = _first_match([
            r"Enseignant\(e\)\s*[:：]\s*([^\n]+)",
            r"Enseignant\s*[:：]\s*([^\n]+)",
            r"Charg[ée]\s+du\s+cours\s*[:：]\s*([^\n]+)",
        ], preview)
        out["groupe"] = _first_match([r"GROUPE\s*(?:N[°ºo]?\s*)?([A-Z0-9\-]+)"], preview)
        membres = _extract_members_from_cover(preview)
        if membres:
            out["membres"] = membres

    if doc_type == "rapport_stage":
        out["entreprise"] = _first_match([
            r"Stage\s+effectu[ée]\s+(?:à|a|au|chez)\s*[:：]?\s*([^\n]+)",
            r"Entreprise\s+d['’]accueil\s*[:：]\s*([^\n]+)",
            r"Structure\s+d['’]accueil\s*[:：]\s*([^\n]+)",
        ], preview)
        out["periode"] = _first_match([r"P[ée]riode\s*[:：]\s*([^\n]+)", r"Du\s+([^\n]+?\s+au\s+[^\n]+)"], preview)
        out["lieu_stage"] = _first_match([r"Lieu\s+du\s+stage\s*[:：]\s*([^\n]+)"], preview)

    if doc_type in {"rapport_stage", "rapport_projet", "memoire"}:
        out["departement"] = _first_match([r"(D[ÉE]PARTEMENT\s+[^\n]+)", r"(DEPARTMENT\s+OF\s+[^\n]+)"], preview)
        if not out.get("departement") and doc_type == "rapport_projet":
            out["departement"] = _infer_department_near_marker(preview, r"RAPPORT\s+DE\s+PROJET")
        if not out.get("departement") and doc_type == "memoire":
            out["departement"] = _infer_memoire_department(preview)
        out["filiere"] = _first_match([r"Fili[èe]re\s*[:：]\s*([^\n]+)"], preview)
        out["niveau"] = _first_match([r"Niveau\s*[:：]\s*([^\n]+)", r"\b(Licence\s*[123]|Master\s*[12])\b"], preview)
        out["etudiant"] = _first_match([
            r"Pr[ée]sent[ée]?\s+par\s*[:：]?\s*([^\n]+)",
            r"R[ée]alis[ée]?\s+par\s*[:：]?\s*([^\n]+)",
            r"Par\s*[:：]?\s*([^\n]+)",
        ], preview)
        out["matricule"] = _first_match([r"Matricule\s*[:：]\s*([A-Z0-9\-]+)"], preview)
        out["encadreur"] = _first_match([r"Encadreur\s*[:：]\s*([^\n]+)", r"Sous\s+la\s+direction\s+de\s*[:：]?\s*([^\n]+)"], preview)
        out["encadreur_academique"] = _first_match([r"Encadreur\s+acad[ée]mique\s*[:：]\s*([^\n]+)"], preview)
        out["encadreur_professionnel"] = _first_match([r"Encadreur\s+professionnel\s*[:：]\s*([^\n]+)", r"Ma[îi]tre\s+de\s+stage\s*[:：]\s*([^\n]+)"], preview)

    if doc_type == "rapport_projet":
        out["type_projet"] = _first_match([r"Type\s*[:：]\s*([^\n]+)", r"Projet\s+(acad[ée]mique|tutor[ée]|d[’']innovation[^\n]*)"], preview)
        out["groupe"] = _first_match([r"GROUPE\s*(?:N[°ºo]?\s*)?([A-Z0-9\-]+)"], preview)
        membres = _extract_members_from_cover(preview)
        if membres:
            out["membres"] = membres

    if doc_type == "memoire":
        out["diplome"] = _first_match([r"obtention\s+du\s+dipl[oô]me\s+de\s+([^\n]+)", r"Dipl[oô]me\s*[:：]\s*([^\n]+)"], preview)
        out["option"] = _first_match([r"Option\s*[:：]\s*([^\n]+)"], preview)
        out["specialite"] = _first_match([r"Sp[ée]cialit[ée]\s*[:：]\s*([^\n]+)"], preview)
        out["co_encadreur"] = _first_match([r"Co[-\s]?encadreur\s*[:：]\s*([^\n]+)", r"Co[-\s]?directeur\s*[:：]\s*([^\n]+)"], preview)
        out["date_soutenance"] = _first_match([r"Date\s+de\s+soutenance\s*[:：]\s*([^\n]+)"], preview)

    return _sanitize_meta({k: v for k, v in out.items() if v not in (None, "", [], {})}, doc_type)


def _all_field_names(doc_type: str):
    names = []
    for field in FORMS.get(doc_type, {}).get("fields", []):
        name = field.get("name")
        if name and name not in names:
            names.append(name)
    return names


def extract_cover_info(text: str, doc_type: str) -> dict:
    """Extrait les infos de couverture déjà présentes dans le texte."""
    if doc_type not in FORMS:
        return {}

    deterministic = _deterministic_extract(text, doc_type)
    fields_str = ", ".join(_all_field_names(doc_type))

    system_prompt = f"""
Tu es un assistant spécialisé dans l'extraction d'informations de documents académiques.

Document de type : {doc_type}

Ta tâche : extraire les métadonnées de couverture suivantes si elles sont présentes dans le texte :
{fields_str}

Règles :
- Cherche seulement dans la zone de couverture.
- Si une information est trouvée, retourne-la telle quelle.
- Si une information n'est PAS trouvée, mets null.
- Pour "membres", retourne une liste d'objets avec nom, matricule, filiere si possible.
- N'invente jamais une valeur absente.
- Si une valeur semble longue, floue ou extraite d'un paragraphe, mets null.
- Les grades sont optionnels et ne doivent jamais bloquer.
- Retourne UNIQUEMENT un objet JSON valide, sans commentaire, sans markdown.
"""

    preview = str(text or "")[:3000]
    ai_data = {}
    try:
        response = ask_ai(system_prompt, preview)
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if match:
            ai_data = json.loads(match.group(0))
    except Exception:
        ai_data = {}

    ai_data = _sanitize_meta(ai_data, doc_type)
    merged = {}
    for name in _all_field_names(doc_type):
        value = deterministic.get(name)
        if value in (None, "", [], {}):
            value = ai_data.get(name)
        value = _sanitize_field_value(name, value, doc_type)
        if value not in (None, "", [], {}):
            merged[name] = value
    return merged


def field_info(field: dict, current_value=None) -> dict:
    info = {
        "name": field["name"],
        "label": field["label"],
        "type": field["type"],
        "required": field.get("required", False),
        "recommended": field.get("recommended", False),
        "current_value": current_value,
    }
    if "placeholder" in field:
        info["placeholder"] = field["placeholder"]
    if "options" in field:
        info["options"] = field["options"]
    if "fields" in field:
        info["fields"] = field["fields"]
    return info


def get_missing_fields(doc_type: str, found_info: dict) -> list:
    """Retourne uniquement les champs obligatoires manquants."""
    if doc_type not in FORMS:
        return []
    missing = []
    for field in FORMS[doc_type]["fields"]:
        value = (found_info or {}).get(field["name"])
        if field.get("required", False) and value in (None, "", [], {}):
            missing.append(field_info(field, value))
    return missing


def get_recommended_missing_fields(doc_type: str, found_info: dict) -> list:
    """Champs utiles pour une cover plus complète, mais non bloquants."""
    if doc_type not in FORMS:
        return []
    missing = []
    for field in FORMS[doc_type]["fields"]:
        value = (found_info or {}).get(field["name"])
        if field.get("recommended", False) and not field.get("required", False) and value in (None, "", [], {}):
            missing.append(field_info(field, value))
    return missing
