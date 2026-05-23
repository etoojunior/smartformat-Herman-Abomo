# SmartFormat v2.0 — GUIDE D'INTÉGRATION RAPIDE

## Ce que contient ce livrable

```
SmartFormat_backend_app_v2.zip   ← dossier app/ complet prêt à remplacer
SmartFormat_frontend_src_v2.zip  ← dossier src/ complet prêt à remplacer
DOCUMENTATION_TECHNIQUE_v2.md   ← analyse complète + guide de maintenance
LISEZ_MOI_EN_PREMIER.md         ← ce fichier
```

---

## Remplacement en 3 étapes

### Étape 1 — Backend

```bash
cd votre_projet/backend/

# Sauvegarde
cp -r app/ app_avant_v2/

# Extraire et remplacer
unzip SmartFormat_backend_app_v2.zip
cp -r backend/app/ ./app/

# Redémarrer
uvicorn app.main:app --reload
```

**Log attendu au démarrage :**
```
SmartFormat API v2.0 démarrée
```

---

### Étape 2 — Frontend

```bash
cd votre_projet/frontend/

# Sauvegarde
cp -r src/ src_avant_v2/

# Extraire et remplacer
unzip SmartFormat_frontend_src_v2.zip
cp -r frontend/src/ ./src/

# Rebuild
npm run dev
```

---

### Étape 3 — Validation

Tester le pipeline complet avec un DOCX académique :

1. Uploader un document → vérifier que `raw_text` s'affiche dans les logs backend
2. Analyser → vérifier que des sections sont détectées
3. Découper → vérifier que `coverage_pct > 70%` dans le rapport (affiché en UI)
4. Améliorer → vérifier que le contenu amélioré est non-vide
5. Générer → télécharger et ouvrir le DOCX

---

## Les 9 bugs corrigés (résumé)

| # | Fichier | Impact | Symptôme |
|---|---------|--------|----------|
| 1 | `section_service.py` | **FATAL** | Tout dans la bibliographie |
| 2 | `section_service.py` | **FATAL** | Titres dupliqués dans le DOCX |
| 3 | `routes/detect_sections.py` | **FATAL** | Aucune section détectée (IA) |
| 4 | `WorkflowContext.jsx` | **FATAL** | Sections originales au lieu d'améliorées |
| 5 | `section_normalizer.py` | **SÉRIEUX** | Perte silencieuse de contenu |
| 6 | `api.js` + `MissingFields.jsx` | **SÉRIEUX** | Métadonnées incorrectes |
| 7 | `body_builder.py` | **SÉRIEUX** | "CHAPITRE I : TABLE DES MATIÈRES" |
| 8 | `AutoWorkflow.jsx` | **MODÉRÉ** | Amélioration sur sections vides |
| 9 | `Generate.jsx` | **MODÉRÉ** | Crash backend sur meta imbriqué |

---

## Règle d'or à ne jamais oublier

**Tout passe par `activeContent`** dans le frontend.
**`raw_text` est obligatoire** — jamais `preview` pour le traitement.
**Normaliser APRÈS le split** — jamais avant.

Pour plus de détails : voir `DOCUMENTATION_TECHNIQUE_v2.md`
