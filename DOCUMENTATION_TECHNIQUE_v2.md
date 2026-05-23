# SmartFormat — Documentation Technique v2.0
## Analyse Architecturale Complète & Reconstruction du Système Documentaire

---

## 1. CAUSES RACINES — DIAGNOSTIC COMPLET

### BUG #1 — FATAL : Décalage d'index dans le parser (section_service.py)

**Impact : Workflow Classique — sections vides, tout dans la bibliographie**

L'ancienne `find_title_line_start()` normalisait le texte pour la recherche
(`unicodedata.normalize` → minuscules sans accents), puis utilisait les indices
du texte normalisé pour découper le texte **original**.

```python
# BUG ORIGINAL
normalized_text = _normalize(text)           # texte transformé
norm_idx = normalized_text.find(norm_title)  # index dans normalized_text
text[norm_idx:]                              # ← FAUX : index décalé dans text original
```

`unicodedata.normalize("NFKD", ...)` peut modifier la longueur du texte :
les caractères accentués multi-octets deviennent des séquences de 2 caractères
(ex : `é` → `e` + combining accent). Résultat : chaque découpe est décalée
de N caractères → le contenu de la section A finit dans la section B, et
tout le texte non mappé s'accumule dans la dernière section (bibliographie).

**Correction (section_service.py v2) :**
`find_title_position()` convertit la position dans le texte normalisé en
position dans le texte original via comptage de `\n` :
```python
norm_idx = norm_text.find(norm_title)
newlines_before = norm_text[:norm_idx].count("\n")
real_pos = _position_after_nth_newline(text, newlines_before)
```

---

### BUG #2 — FATAL : Le titre de section inclus dans le contenu (section_service.py)

**Impact : Titres dupliqués dans le DOCX**

```python
# BUG ORIGINAL
content = text[line_start:end]  # line_start = début de la ligne du titre
                                # → le titre lui-même est dans content
```

Le titre apparaissait donc deux fois dans le DOCX : une fois dans le heading
généré par `body_builder`, une fois dans le contenu textuel.

**Correction :** `_skip_title_line()` avance jusqu'au `\n` suivant avant
d'extraire le contenu.

---

### BUG #3 — FATAL : Import inexistant dans detect_sections (routes/detect_sections.py)

**Impact : Workflow IA — route 500 au premier appel**

```python
# BUG ORIGINAL
from app.models.request import TextRequest  # fichier = request_models.py → ImportError
```

FastAPI enregistre la route mais l'import échoue à l'exécution → la route
retourne 500 → aucune section détectée → workflow IA vide.

**Correction :** `TextRequest` défini localement dans le fichier route.

---

### BUG #4 — FATAL : Deux sources de vérité contradictoires (WorkflowContext.jsx)

**Impact : Workflow IA — sections originales parfois envoyées à la place des améliorées**

```javascript
// BUG ORIGINAL — dans Generate.jsx
const content = Object.keys(improvedSections).length > 0
  ? improvedSections    // ← condition vérifiée localement
  : sectionsContent

// BUG ORIGINAL — dans AutoWorkflow.jsx (condition différente !)
const content = data.improved || sectionsContent  // ← autre logique
```

Les deux pages calculaient `activeContent` différemment. Selon le chemin
de navigation, le contenu utilisé pour la génération pouvait diverger.

**Correction :** `activeContent` calculé une seule fois dans `WorkflowContext`
via `useMemo`. Toutes les pages consomment `activeContent` directement,
sans jamais le recalculer.

---

### BUG #5 — SÉRIEUX : Normalizer écrase les contenus en collision (section_normalizer.py)

**Impact : Perte silencieuse de contenu (ex : bibliographie + références)**

```python
# BUG ORIGINAL
if nk not in normalized:
    normalized[nk] = content
    continue
# → le else après continue n'était jamais atteint
# → "references" et "bibliographie" → même clé → perte de l'un des deux
```

**Correction :** Fusion explicite avec séparateur `\n\n` + log de chaque collision.

---

### BUG #6 — SÉRIEUX : getMissingFields envoyait du texte brut (api.js)

**Impact : Détection métadonnées incorrecte, doublonnage de traitement IA**

```javascript
// BUG ORIGINAL
const data = await getMissingFields(documentType, { text: extractedText })
// Le backend attendait { document_type, extracted_data: { champ: valeur } }
// Il recevait { text: "...5000 chars de texte brut..." }
```

**Correction :** `getMissingFields(documentType, foundData)` où `foundData`
est l'objet de métadonnées structuré déjà extrait lors de l'upload.

---

### BUG #7 — SÉRIEUX : table_matieres et préliminaires numérotés en chapitres (body_builder.py)

**Impact : "CHAPITRE I : TABLE DES MATIÈRES" dans le DOCX**

`NON_NUMBERED` ne contenait pas `table_matieres`, `dedicace`, `remerciements`,
`resume`, `annexes` → ces sections recevaient un numéro de chapitre.

**Correction :** Extension de `NON_NUMBERED` avec toutes les sections
structurelles non numérotées.

---

### BUG #8 — MODÉRÉ : State React asynchrone utilisé en synchrone (AutoWorkflow.jsx)

**Impact : Amélioration envoyée avec sections vides dans certaines conditions**

```javascript
// BUG ORIGINAL
setSectionsContent(content)     // asynchrone — pas encore mis à jour
await improveSections(sectionsContent)  // ← lit l'ANCIEN state !
```

**Correction :** Toutes les étapes du pipeline utilisent `data.*` (objet
local synchrone), pas le state React entre les appels asynchrones.

---

### BUG #9 — MODÉRÉ : buildMeta incluait des objets imbriqués (Generate.jsx)

**Impact : Crash Pydantic backend sur meta avec membres: [{name: "..."}]**

**Correction :** `cleanMeta()` filtre `typeof v === 'object'` en plus des
valeurs null/vide.

---

## 2. ARCHITECTURE v2.0 — SOURCE DE VÉRITÉ UNIQUE

### 2.1 Modèle documentaire canonique

Même structure du frontend au backend, sans format concurrent :

```json
{
  "document_type": "memoire | rapport_stage | rapport_projet | expose | demande",
  "meta": {
    "titre": "...",
    "etudiant": "...",
    "encadreur": "...",
    "annee": "2024-2025",
    "header_style": "memoire | standard"
  },
  "sections_content": {
    "introduction_generale": "Texte complet de la section...",
    "revue_litterature": "Texte complet...",
    "materiel_methodes": "Texte complet...",
    "resultats_discussion": "Texte complet...",
    "conclusion_generale": "Texte complet...",
    "references_bibliographiques": "Texte complet..."
  }
}
```

**Règles absolues :**
- Clés `sections_content` → toujours snake_case via `section_normalizer.py`
- Valeurs → toujours `string` (jamais `null`, jamais objet)
- `activeContent` dans `WorkflowContext` → source finale unique pour la génération

---

### 2.2 Pipeline documentaire complet

```
┌─────────────────────────────────────────────────────┐
│  UPLOAD DOCX/PDF/TXT                                │
│  [Backend] extract_text() → string brut COMPLET    │
│  [Backend] detect_document_type() → doc_type       │
│  [Backend] extract_cover_info() → extracted_meta   │
│  [Backend] get_missing_fields() → missing_fields[] │
│  → Retour : { raw_text, document_type, preview,    │
│              extracted_meta, missing_fields }       │
└───────────────────┬─────────────────────────────────┘
                    │ raw_text (COMPLET, jamais tronqué)
                    ▼
┌─────────────────────────────────────────────────────┐
│  [Frontend] WorkflowContext.SET_UPLOAD              │
│  extractedText = raw_text                           │
│  Reset complet du downstream                        │
└───────────────────┬─────────────────────────────────┘
                    │ extractedText
                    ▼
┌─────────────────────────────────────────────────────┐
│  DÉTECTION SECTIONS                                 │
│  [Backend] detect_sections(text) → sections[]      │
│  ← Titres lisibles : ["Introduction", "Conclusion"]│
└───────────────────┬─────────────────────────────────┘
                    │ sections[]
                    ▼
┌─────────────────────────────────────────────────────┐
│  DÉCOUPAGE (Bug #1 et #2 corrigés ici)              │
│  [Backend] find_title_position() → index ORIGINAL  │
│  [Backend] _skip_title_line() → saute la ligne     │
│  [Backend] split_text_by_sections() → {titre: txt} │
│  [Backend] validate_split() → rapport couverture   │
│  [Backend] normalize_sections() → {snake_key: txt} │
│  → Retour : { sections_content, debug_report }     │
└───────────────────┬─────────────────────────────────┘
                    │ { sections_content, debug_report }
                    ▼
┌─────────────────────────────────────────────────────┐
│  [Frontend] WorkflowContext                         │
│  SET_SECTIONS_CONTENT → sectionsContent             │
│  SET_SPLIT_REPORT → splitReport (affiché en UI)    │
│  activeContent = sectionsContent (pas encore amél.)│
└───────────────────┬─────────────────────────────────┘
                    │ sectionsContent (objet local data.*)
                    ▼
┌─────────────────────────────────────────────────────┐
│  AMÉLIORATION IA                                    │
│  [Backend] improve_document_sections(sections)      │
│  → Retour : { improved_sections }                  │
│  Fallback si vide → sections originales             │
└───────────────────┬─────────────────────────────────┘
                    │ improved_sections
                    ▼
┌─────────────────────────────────────────────────────┐
│  [Frontend] WorkflowContext                         │
│  SET_IMPROVED_SECTIONS → improvedSections           │
│  activeContent = improvedSections (recalculé auto) │
└───────────────────┬─────────────────────────────────┘
                    │ activeContent (TOUJOURS la source finale)
                    ▼
┌─────────────────────────────────────────────────────┐
│  GÉNÉRATION DOCX                                    │
│  [Frontend] buildMeta(foundData, formData) → meta  │
│  [Backend] generate_docx({doc_type, meta, content})│
│  → normalize_sections() (défensive, 1 seule fois)  │
│  → DocumentBuilder → template                      │
│  → body_builder (NON_NUMBERED étendu)              │
│  → Retour : fichier .docx                          │
└─────────────────────────────────────────────────────┘
```

---

## 3. FICHIERS MODIFIÉS — RÉCAPITULATIF

### Backend (`app/`)

| Fichier | Bug corrigé | Nature |
|---------|------------|--------|
| `services/section_service.py` | #1 #2 | Reconstruction complète |
| `services/section_normalizer.py` | #5 | Reconstruction partielle |
| `routes/upload.py` | — | Logging + validation raw_text |
| `routes/detect_sections.py` | #3 | Import local TextRequest |
| `routes/split_sections.py` | — | Retourne debug_report |
| `routes/improve_sections.py` | — | Logging + fallback |
| `routes/generate.py` | #9 | Validation + logging |
| `services/docx/templates/shared/body_builder.py` | #7 | NON_NUMBERED étendu |
| `main.py` | — | Logging centralisé |

### Frontend (`src/`)

| Fichier | Bug corrigé | Nature |
|---------|------------|--------|
| `context/WorkflowContext.jsx` | #4 | activeContent useMemo |
| `services/api.js` | #6 | getMissingFields payload |
| `pages/Upload.jsx` | #4 | raw_text sans fallback preview |
| `pages/Analyze.jsx` | — | debug_report affiché |
| `pages/Improve.jsx` | #8 | Fallback si résultat vide |
| `pages/MissingFields.jsx` | #6 | foundData au lieu de texte |
| `pages/Generate.jsx` | #4 #9 | activeContent uniquement |
| `pages/AutoWorkflow.jsx` | #4 #8 | data.* local synchrone |

---

## 4. POINTS CRITIQUES À NE JAMAIS MODIFIER

### 4.1 Ne jamais normaliser le texte AVANT le split

```python
# ✅ CORRECT — ordre strict
raw_result = split_text_by_sections(original_text, sections)  # texte original
normalized = normalize_sections(raw_result)                    # clés après

# ❌ INTERDIT — détruit les indices
text = normalize(original_text)
split_text_by_sections(text, sections)  # indices décalés !
```

### 4.2 Ne jamais recalculer activeContent localement

```javascript
// ✅ CORRECT — source unique
const { activeContent } = useWorkflow()
// activeContent est toujours cohérent (improved > original)

// ❌ INTERDIT — peut diverger du contexte
const content = improvedSections.length > 0 ? improvedSections : sectionsContent
```

### 4.3 Variables locales pour le pipeline asynchrone

```javascript
// ✅ CORRECT — data.* local, synchrone
const data = {}
data.text = uploadResult.raw_text
data.sections = detectResult.sections
data.sectionsContent = splitResult.sections_content
// Utiliser data.sectionsContent dans l'appel suivant ← synchrone

// ❌ INTERDIT — state React asynchrone
setSectionsContent(content)       // setState asynchrone
await improveSections(sectionsContent)  // lit l'ANCIEN state !
```

### 4.4 raw_text est obligatoire — jamais preview comme texte de traitement

```javascript
// ✅ CORRECT
const rawText = uploadResult.raw_text
if (!rawText?.trim()) throw new Error('raw_text absent')

// ❌ INTERDIT — preview = 500 chars seulement
const text = uploadResult.raw_text || uploadResult.preview
```

### 4.5 buildMeta filtre les objets imbriqués

```javascript
// ✅ CORRECT
const clean = (obj) => Object.fromEntries(
  Object.entries(obj).filter(([, v]) =>
    v !== null && v !== undefined && v !== '' && typeof v !== 'object'
  )
)
```

---

## 5. INSTRUCTIONS D'INTÉGRATION

### 5.1 Remplacer le backend

```bash
# Sauvegarde de l'existant
cp -r app/ app_backup_$(date +%Y%m%d)/

# Extraire l'archive livrée
unzip SmartFormat_backend_app_v2.zip

# Remplacer (le dossier app/ dans l'archive)
# L'archive contient : backend/app/
# Copier dans votre structure :
cp -r backend/app/ ./app/

# Redémarrer
uvicorn app.main:app --reload
```

### 5.2 Remplacer le frontend

```bash
# Sauvegarde
cp -r src/ src_backup_$(date +%Y%m%d)/

# Extraire l'archive livrée
unzip SmartFormat_frontend_src_v2.zip

# Remplacer (le dossier src/ dans l'archive)
cp -r frontend/src/ ./src/

# Rebuild
npm run dev   # développement
npm run build # production
```

### 5.3 Vérification post-intégration

Après le démarrage, vérifier dans les logs backend :

```
SmartFormat API v2.0 démarrée          ← main.py OK
```

Puis tester le pipeline complet :

1. **Upload** → les logs doivent montrer :
   ```
   [UPLOAD] Texte extrait : XXXX chars
   [UPLOAD] Type : memoire
   ```

2. **Detect** → les logs doivent montrer :
   ```
   [DETECT] X sections : ['Introduction', ...]
   ```

3. **Split** → les logs doivent montrer :
   ```
   [SPLIT] ✓ 'Introduction' @ position 1234
   [SPLIT_ROUTE] Couverture=XX%, vides=[], ok=True
   ```

4. **Generate** → les logs doivent montrer :
   ```
   [GENERATE] ✓ 'introduction_generale' → XXX chars
   [GENERATE] DOCX généré : ...
   ```

---

## 6. DIAGNOSTIC — GUIDE DE DÉPANNAGE

### Sections vides dans le DOCX généré

**Étape 1** — Vérifier le rapport de découpage dans la console browser :
```
[Workflow] sectionsContent : X sections, Y non-vides
```
Si `Y < X` → problème de split.

**Étape 2** — Vérifier les logs backend :
```
[SPLIT] ✗ 'MonTitre' → NON TROUVÉ
```
Le titre retourné par l'IA n'existe pas tel quel dans le texte.
→ Relancer avec un type de document différent ou vérifier le document source.

**Étape 3** — Vérifier `debug_report.coverage_pct` dans la réponse API :
- > 70% → découpage correct
- < 50% → le texte et les titres ne correspondent pas

---

### Tout le contenu dans la bibliographie

**Cause :** BUG #1 non corrigé (vérifier que section_service.py est bien v2.0)
```bash
head -4 app/services/section_service.py
# Doit afficher : "Version 2.0 — Reconstruction complète."
```

---

### Erreur 500 sur /api/detect_sections

**Cause :** BUG #3 non corrigé (import TextRequest)
```bash
head -10 app/routes/detect_sections.py
# Doit afficher : "class TextRequest(BaseModel):" en local
```

---

### activeContent vide lors de la génération

**Cause :** BUG #4 ou pipeline interrompu avant split.
Vérifier dans la console browser :
```
[Workflow] activeContent : source=sections, 0 sections, 0 non-vides
```
→ Retourner à l'étape d'analyse et relancer le découpage.

---

### Crash backend sur génération (Pydantic error)

**Cause :** BUG #9 — meta contient des objets imbriqués.
```bash
# Vérifier que cleanMeta filtre les objets dans Generate.jsx
grep "typeof v !== 'object'" src/pages/Generate.jsx
```

---

## 7. AJOUTER UN NOUVEAU TYPE DE DOCUMENT

### Backend

**1. Structure** (`app/chartes/structure.py`) :
```python
STRUCTURE["nouveau_type"] = {
    "pre": ["dedicace", "remerciements", "resume", "table_matieres"],
    "chapters": ["introduction", "chapitre_1", "chapitre_2", "conclusion"],
    "post": ["references_bibliographiques", "annexes"],
}
```

**2. Template** (`app/services/docx/templates/nouveau_type/`) :
Créer `config.py`, `cover.py`, `template.py` en copiant un template existant.

**3. Route generate** (`app/routes/generate.py`) :
Ajouter dans le `Literal` de `GenerateRequest`.

### Frontend

Ajouter dans `DOC_TYPES` / `DOC_TYPE_NAMES` dans :
- `pages/Upload.jsx`
- `pages/Analyze.jsx`
- `pages/AutoWorkflow.jsx`
- `pages/Generate.jsx`

---

## 8. CHECKLIST DE VALIDATION COMPLÈTE

### Backend
- [ ] `head -4 app/services/section_service.py` → "Version 2.0"
- [ ] `grep "table_matieres" app/services/docx/templates/shared/body_builder.py` → présent dans NON_NUMBERED
- [ ] `grep "class TextRequest" app/routes/detect_sections.py` → défini localement
- [ ] `grep "debug_report" app/routes/split_sections.py` → retourné dans la réponse
- [ ] `grep "sections_content vide" app/routes/generate.py` → validation présente

### Frontend
- [ ] `grep "useMemo" src/context/WorkflowContext.jsx` → activeContent en useMemo
- [ ] `grep "extracted_data" src/services/api.js` → payload getMissingFields corrigé
- [ ] `grep "raw_text est OBLIGATOIRE" src/pages/Upload.jsx` → pas de fallback preview
- [ ] `grep "activeContent.*SOURCE UNIQUE" src/pages/Generate.jsx` → source unique
- [ ] `grep "uploadResult.raw_text" src/pages/AutoWorkflow.jsx` → raw_text utilisé

### Pipeline end-to-end
- [ ] Upload d'un DOCX → `raw_text` présent et non-vide dans la réponse
- [ ] detect_sections → au moins 1 section retournée
- [ ] split_sections → `debug_report.coverage_pct > 70`
- [ ] Aucune section vide après split d'un document avec contenu
- [ ] improve_sections → même nombre de sections en entrée et en sortie
- [ ] generate → DOCX téléchargeable, sections non-vides, pas de "CHAPITRE I : TABLE DES MATIÈRES"
- [ ] Console browser : aucune erreur WorkflowContext

---

*SmartFormat v2.0 — Pipeline documentaire stable et maintenable*
