from app.services.docx.generator import generate_docx


if __name__ == "__main__":

    long_text = """
Lorem ipsum dolor sit amet, consectetur adipiscing elit. 
Suspendisse varius enim in eros elementum tristique. 
Duis cursus, mi quis viverra ornare, eros dolor interdum nulla.

Praesent commodo cursus magna, vel scelerisque nisl consectetur.
Curabitur blandit tempus porttitor.
Integer posuere erat a ante venenatis dapibus posuere velit aliquet.
""" * 5


    data = {
        "meta": {
            "universite": "Universite de Yaounde I",
            "faculte": "Faculte des Sciences",
            "departement": "Informatique",
            "specialite": "Genie Logiciel",
            "type_document": "Memoire",
            "theme": "Systeme intelligent de generation automatique de documents académiques",
            "etudiant": "Herman Abomo",
            "encadreur": "Dr Nsom",
            "annee_academique": "2025-2026"
        },

        "sections_content": {
            "dedicace": long_text,
            "remerciements": long_text,
            "resume": long_text,
            "abstract": long_text,

            "introduction_generale": f"""
1.1 Contexte de l’étude
{long_text}

1.2 Problematique
{long_text}

1.2.1 Detail du probleme
{long_text}

1.3 Objectifs
{long_text}
""",

            "revue_litterature": f"""
1. Travaux existants
{long_text}

1.1 Approches classiques
{long_text}

1.1.1 Limites
{long_text}

1.2 Approches modernes
{long_text}
""",

            "materiel_methodes": f"""
1. Methodologie
{long_text}

1.1 Architecture du systeme
{long_text}

1.1.1 Backend
{long_text}

1.1.2 Frontend
{long_text}

1.2 Technologies utilisees
{long_text}
""",

            "resultats_discussion": f"""
1. Resultats
{long_text}

1.1 Analyse des performances
{long_text}

1.1.1 Evaluation
{long_text}

1.2 Discussion
{long_text}
""",

            "conclusion_generale": f"""
Conclusion generale
{long_text}

Perspectives futures
{long_text}
"""
        }
    }

    print("🚀 Génération du document long...")

    path = generate_docx(data, "test_long.docx")

    print("✅ Document généré :", path)