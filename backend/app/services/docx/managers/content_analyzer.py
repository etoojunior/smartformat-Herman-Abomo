"""
Analyseur intelligent de contenu pour figures et tableaux.
Détecte les éléments implicites et propose des captions.
"""

import re
import json


class ContentAnalyzer:

    def __init__(self, ai_service=None):
        self.ai = ai_service

    def analyze(self, text: str, section_title: str = "") -> dict:

        if not isinstance(text, str):
            return {
                "figures": [],
                "tableaux": [],
                "images": [],
                "alerts": []
            }

        result = self._detect_explicit(text)

        has_explicit = (
            "[FIGURE]" in text or
            "[TABLE]" in text or
            "[IMAGE]" in text
        )

        if self.ai and text.strip() and not has_explicit:

            print("🤖 IA activée pour analyse implicite...")

            implicit = self._detect_implicit(text, section_title)

            result["figures"] += implicit.get("figures", [])
            result["tableaux"] += implicit.get("tableaux", [])
            result["images"] += implicit.get("images", [])

            print(
                f"   → Figures: {len(result['figures'])}, "
                f"Tableaux: {len(result['tableaux'])}, "
                f"Images: {len(result['images'])}"
            )

        return result

    def _detect_explicit(self, text: str) -> dict:

        figures = []
        tableaux = []
        images = []

        for i, line in enumerate(text.split("\n")):

            line = line.strip()

            if "[FIGURE]" in line:
                caption = self._extract_caption(line)

                figures.append({
                    "caption": caption,
                    "position": i
                })

            elif "[TABLE]" in line or "[TABLEAU]" in line:
                caption = self._extract_caption(line)

                tableaux.append({
                    "caption": caption,
                    "position": i
                })

            elif "[IMAGE]" in line:
                caption = self._extract_caption(line)
                src = self._extract_src(line)

                images.append({
                    "caption": caption,
                    "src": src,
                    "position": i
                })

        return {
            "figures": figures,
            "tableaux": tableaux,
            "images": images,
            "alerts": []
        }

    def _detect_implicit(self, text: str, section_title: str) -> dict:

        prompt = self._build_prompt(text, section_title)

        try:
            response = self.ai(prompt, text[:3000])

            if not response:
                return {
                    "figures": [],
                    "tableaux": [],
                    "images": [],
                    "alerts": []
                }

            return self._parse_ai_response(response)

        except Exception as e:
            print(f"   ⚠️ Erreur IA implicite: {e}")

            return {
                "figures": [],
                "tableaux": [],
                "images": [],
                "alerts": []
            }

    def _build_prompt(self, text: str, title: str) -> str:

        return f"""
Analyse ce contenu académique et détecte les figures, tableaux et images.

Titre de section : {title}

Contenu :
{text[:3000]}

Retourne UNIQUEMENT un JSON valide avec :
{{
    "figures": [{{"caption": "description"}}],
    "tableaux": [{{"caption": "description", "wide": false}}],
    "images": [{{"caption": "description", "src": ""}}]
}}

Règles :
- figure = schéma, graphique, organigramme
- image = illustration, photo, capture
- captions sans numéro
- wide=true si le tableau a plus de 5 colonnes
- si rien détecté : listes vides
"""

    def _parse_ai_response(self, response: str) -> dict:

        try:

            clean = response.strip()

            if clean.startswith("```"):

                lines = clean.split("\n")

                if len(lines) > 1:
                    clean = "\n".join(lines[1:])

                clean = clean.replace("```", "").strip()

            data = json.loads(clean)

            data.setdefault("figures", [])
            data.setdefault("tableaux", [])
            data.setdefault("images", [])
            data.setdefault("alerts", [])

            return data

        except Exception:
            return {
                "figures": [],
                "tableaux": [],
                "images": [],
                "alerts": []
            }

    def _extract_caption(self, line: str) -> str:

        match = re.search(r"caption=(.+)", line)

        if match:
            return match.group(1).strip()

        return ""

    def _extract_src(self, line: str) -> str:

        match = re.search(r"src=(.+)", line)

        if match:
            return match.group(1).strip()

        return ""