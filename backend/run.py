# run_expose_test.py

from app.services.docx.generator import generate_docx

print("=" * 60)
print("🚀 TEST EXPOSÉ")
print("=" * 60)

data = {
    "document_type": "expose",
    "meta": {
        "ue": "TIC345 CLOUD COMPUTING ET VIRTUALISATION",
        "titre": "Les architectures serverless",
        "theme": "Déploiement d'une fonction Lambda avec API Gateway sur AWS",
        "niveau": "Licence 3",
        "filiere": "Génie Logiciel",
        "groupe": "4",
        "membres": [
            {"nom": "MBOUMBA Jean Calvin", "matricule": "22U00001", "filiere": "Génie Logiciel"},
            {"nom": "ETOUNDI Marie Claire", "matricule": "22U00015", "filiere": "Génie Logiciel"},
            {"nom": "ABENA Paul Roger", "matricule": "22U00042", "filiere": "Génie Logiciel"}
        ],
        "enseignant": "Dr. KENGNI",
        "annee_academique": "2025-2026"
    },
    "sections_content": {
        "introduction": "Le cloud computing a révolutionné la façon dont les entreprises déploient leurs applications. Les architectures serverless représentent une évolution majeure dans ce domaine, permettant aux développeurs de se concentrer sur le code sans gérer l'infrastructure sous-jacente.",
        "conclusion": "En définitive, les architectures serverless offrent une flexibilité et une scalabilité sans précédent pour les applications modernes. AWS Lambda et API Gateway constituent des outils puissants pour le déploiement de fonctions sans serveur.",
        "references_bibliographiques": "AWS Documentation. (2025). AWS Lambda Developer Guide.\nMicrosoft. (2025). Azure Functions Documentation.\nGoogle Cloud. (2025). Cloud Run Documentation."
    }
}

print("📝 Génération de l'exposé...")
path = generate_docx(data, "test_expose.docx")
print(f"✅ Document généré : {path}")
print("=" * 60)