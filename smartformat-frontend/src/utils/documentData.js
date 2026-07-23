export const EMPTY_SECTION_MESSAGES = [
  'aucune entrée de table',
  'aucune entrée de figure',
  'aucune entrée',
]

export const TECHNICAL_SECTION_KEYS = new Set([
  'page_garde',
  'dedicace',
  'remerciements',
  'resume',
  'abstract',
  'table_matieres',
  'table_des_matieres',
  'sommaire',
  'liste_figures',
  'liste_des_figures',
  'liste_tableaux',
  'liste_des_tableaux',
  'liste_abreviations',
  'liste_des_abreviations',
  'references_bibliographiques',
  'bibliographie',
  'annexes',
  'annexe',
])

export const SECTION_LABELS = {
  page_garde: 'Page de garde',
  dedicace: 'Dédicace',
  remerciements: 'Remerciements',
  resume: 'Résumé',
  abstract: 'Abstract',
  table_matieres: 'Table des matières',
  table_des_matieres: 'Table des matières',
  sommaire: 'Sommaire',
  liste_figures: 'Liste des figures',
  liste_des_figures: 'Liste des figures',
  liste_tableaux: 'Liste des tableaux',
  liste_des_tableaux: 'Liste des tableaux',
  liste_abreviations: 'Liste des abréviations',
  liste_des_abreviations: 'Liste des abréviations',
  introduction: 'Introduction',
  introduction_generale: 'Introduction générale',
  revue_litterature: 'Revue de littérature',
  materiel_methodes: 'Matériel et méthodes',
  resultats_discussion: 'Résultats et discussion',
  analyse_besoins: 'Analyse des besoins',
  conception: 'Conception',
  realisation: 'Réalisation',
  developpement: 'Développement',
  tests_resultats: 'Tests et résultats',
  presentation_entreprise: "Présentation de l'entreprise",
  difficultes_rencontrees: 'Difficultés rencontrées',
  conclusion: 'Conclusion',
  conclusion_generale: 'Conclusion générale',
  references_bibliographiques: 'Références bibliographiques',
  bibliographie: 'Bibliographie',
  annexes: 'Annexes',
  glossaire: 'Glossaire',
}


const DOC_TECHNICAL_SECTIONS = {
  memoire: ['page_garde', 'table_matieres', 'liste_figures', 'liste_tableaux'],
  rapport_stage: ['page_garde', 'table_matieres', 'liste_figures', 'liste_tableaux'],
  rapport_projet: ['page_garde', 'table_matieres', 'liste_figures', 'liste_tableaux'],
  expose: ['page_garde', 'sommaire', 'liste_figures', 'liste_tableaux'],
  demande: [],
}

const TECHNICAL_ALIASES = {
  table_matieres: ['table_des_matieres', 'sommaire'],
  table_des_matieres: ['table_matieres', 'sommaire'],
  sommaire: ['table_matieres', 'table_des_matieres'],
  liste_figures: ['liste_des_figures'],
  liste_des_figures: ['liste_figures'],
  liste_tableaux: ['liste_des_tableaux'],
  liste_des_tableaux: ['liste_tableaux'],
  bibliographie: ['references_bibliographiques'],
  references_bibliographiques: ['bibliographie'],
  annexes: ['annexe'],
  annexe: ['annexes'],
}

function hasEquivalentKey(entries, key) {
  if (entries.has(key)) return true
  return (TECHNICAL_ALIASES[key] || []).some(alias => entries.has(alias))
}

export function getExpectedTechnicalSections(documentType, visualManifest = {}, sectionsContent = {}) {
  const stats = getVisualStats(visualManifest, sectionsContent)
  const keys = DOC_TECHNICAL_SECTIONS[documentType] || []
  return keys.filter(key => {
    if (key === 'liste_figures') return stats.figures > 0 || stats.images > 0
    if (key === 'liste_tableaux') return stats.tables > 0 || stats.excelObjects > 0
    return true
  }).map(key => ({
    key,
    generated: true,
    role: 'section_technique',
    display_title: SECTION_LABELS[key] || key,
    preview: key === 'liste_figures'
      ? 'Page technique générée par SmartFormat à partir des légendes de figures/images détectées.'
      : key === 'liste_tableaux'
        ? 'Page technique générée par SmartFormat à partir des légendes de tableaux/objets Excel détectés.'
        : 'Page technique générée par le moteur SmartFormat selon le type de document.',
  }))
}

export function normalizeSectionKey(value) {
  if (!value) return ''
  if (typeof value === 'string') return value
  return value.key || value.name || value.canonical_key || value.canonicalKey || value.id || ''
}

export function getSectionDisplayLabel(key, detail = null) {
  const label = detail?.display_title || detail?.displayTitle || detail?.title || detail?.label
  if (label) return label
  return SECTION_LABELS[key] || String(key || '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function isTechnicalSectionKey(key = '') {
  return TECHNICAL_SECTION_KEYS.has(String(key))
}

export function isMeaningfulContent(value, key = '') {
  if (isTechnicalSectionKey(key)) return true
  if (value === undefined || value === null) return false
  if (Array.isArray(value)) return value.some(item => isMeaningfulContent(item))
  if (typeof value === 'object') return Object.values(value).some(item => isMeaningfulContent(item))
  const text = String(value).replace(/\s+/g, ' ').trim()
  if (!text) return false
  const lower = text.toLowerCase()
  if (EMPTY_SECTION_MESSAGES.some(msg => lower.includes(msg))) return false
  return true
}

function normalizeSectionDetail(detail) {
  if (typeof detail === 'string') return { key: detail }
  if (!detail || typeof detail !== 'object') return null
  const key = normalizeSectionKey(detail)
  if (!key) return null
  return { ...detail, key }
}

export function getRealSectionEntries(sectionsContent = {}) {
  return Object.entries(sectionsContent || {}).filter(([key, value]) => isMeaningfulContent(value, key))
}

export function getRealSectionKeys(sectionsContent = {}) {
  return getRealSectionEntries(sectionsContent).map(([key]) => key)
}

export function getDisplaySectionEntries(sectionsContent = {}, detectedSections = [], sectionDetails = [], options = {}) {
  const entries = new Map()
  const { documentType = null, visualManifest = {} } = options || {}

  getExpectedTechnicalSections(documentType, visualManifest, sectionsContent).forEach(detail => {
    if (!hasEquivalentKey(entries, detail.key)) {
      entries.set(detail.key, { key: detail.key, value: detail.preview || '', detail })
    }
  })

  Object.entries(sectionsContent || {}).forEach(([key, value]) => {
    if (!isMeaningfulContent(value, key)) return
    const existingKey = hasEquivalentKey(entries, key)
      ? [key, ...(TECHNICAL_ALIASES[key] || [])].find(k => entries.has(k))
      : null
    if (existingKey) {
      entries.set(existingKey, { ...entries.get(existingKey), key: existingKey, value, detail: { ...(entries.get(existingKey)?.detail || {}), generated: false } })
    } else {
      entries.set(key, { key, value })
    }
  })

  ;(detectedSections || []).forEach(item => {
    const key = normalizeSectionKey(item)
    if (!key || hasEquivalentKey(entries, key)) return
    const value = sectionsContent?.[key] ?? ''
    if (isTechnicalSectionKey(key) || isMeaningfulContent(value, key)) entries.set(key, { key, value })
  })

  ;(sectionDetails || []).map(normalizeSectionDetail).filter(Boolean).forEach(detail => {
    const existingKey = hasEquivalentKey(entries, detail.key)
      ? [detail.key, ...(TECHNICAL_ALIASES[detail.key] || [])].find(k => entries.has(k))
      : detail.key
    const value = sectionsContent?.[detail.key] ?? detail.preview ?? detail.snippet ?? entries.get(existingKey)?.value ?? ''
    if (!entries.has(existingKey)) {
      if (isTechnicalSectionKey(detail.key) || isMeaningfulContent(value, detail.key)) entries.set(existingKey, { key: existingKey, value })
    }
    entries.set(existingKey, { ...entries.get(existingKey), detail: { ...(entries.get(existingKey)?.detail || {}), ...detail, key: existingKey } })
  })

  return Array.from(entries.values()).map(item => [item.key, item.value, item.detail || null])
}

export function stringifySection(value) {
  if (value === undefined || value === null) return ''
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(stringifySection).filter(Boolean).join('\n')
  if (typeof value === 'object') return Object.values(value).map(stringifySection).filter(Boolean).join('\n')
  return String(value)
}

export function getSectionSnippet(value, max = 260) {
  const text = stringifySection(value).replace(/\s+/g, ' ').trim()
  if (!text) return 'Section détectée par le moteur.'
  return text.length > max ? `${text.slice(0, max).trim()}…` : text
}

function countList(...values) {
  for (const value of values) {
    if (Array.isArray(value)) return value.length
    if (value && typeof value === 'object') return Object.keys(value).length
    const n = Number(value)
    if (Number.isFinite(n)) return n
  }
  return 0
}

export function getVisualStats(visualManifest = {}, sectionsContent = {}) {
  const manifest = visualManifest || {}
  const figures = countList(manifest.figures, manifest.figure_entries, manifest.figures_count, manifest.figureCount)
  const tables = countList(manifest.tables, manifest.table_entries, manifest.tables_count, manifest.tableCount)
  const images = countList(manifest.images, manifest.image_entries, manifest.images_count, manifest.imageCount)
  const excelObjects = countList(manifest.excel_objects, manifest.excelObjects, manifest.ole_objects, manifest.objects_excel)
  const annexVisuals = countList(manifest.annex_visuals, manifest.annexVisuals)

  const text = stringifySection(sectionsContent)
  return {
    figures: figures || (text.match(/\[FIGURE\]|Figure\s+\d+/gi) || []).length,
    tables: tables || (text.match(/\[TABLE\]|Tableau\s+\d+/gi) || []).length,
    images: images || (text.match(/\[IMAGE\]/gi) || []).length,
    excelObjects: excelObjects || (text.match(/\[VISUAL_OBJECT\]|kind=excel|\[OBJECT\]/gi) || []).length,
    annexVisuals,
  }
}

export function filterValuesByFields(values = {}, fields = []) {
  const allowed = new Set((fields || []).map(f => f?.name).filter(Boolean))
  const cleaned = {}
  Object.entries(values || {}).forEach(([key, value]) => {
    const normalizedKey = key === 'matiere' && allowed.has('ue') ? 'ue' : key
    if (allowed.has(normalizedKey)) cleaned[normalizedKey] = value
  })
  return cleaned
}

export function mergeDetectedValues(fields = [], ...sources) {
  const merged = {}
  ;(fields || []).forEach(field => {
    if (!field?.name) return
    for (const source of sources) {
      const value = source?.[field.name] ?? (field.name === 'ue' ? source?.matiere : undefined)
      if (value !== undefined && value !== null && value !== '') {
        merged[field.name] = value
        break
      }
    }
  })
  return merged
}

function ensureField(fields, targetName, fieldToInsert, afterName = null) {
  if (fields.some(f => f.name === targetName)) return fields
  if (!afterName) return [...fields, fieldToInsert]
  const index = fields.findIndex(f => f.name === afterName)
  if (index === -1) return [...fields, fieldToInsert]
  return [...fields.slice(0, index + 1), fieldToInsert, ...fields.slice(index + 1)]
}

function dedupeFields(fields = []) {
  const seen = new Set()
  return fields.filter(field => {
    if (!field?.name) return false
    if (seen.has(field.name)) return false
    seen.add(field.name)
    return true
  })
}

export function normalizeFieldsForDocType(docType, fields = []) {
  if (!Array.isArray(fields)) return []

  const rules = {
    expose: {
      allowed: ['etablissement', 'departement', 'classe', 'niveau', 'ue', 'theme', 'membres', 'etudiant', 'enseignant', 'annee_academique', 'annee'],
      required: ['departement', 'niveau', 'ue', 'theme', 'membres', 'enseignant', 'annee_academique'],
    },
    rapport_stage: {
      allowed: ['etablissement', 'departement', 'filiere', 'niveau', 'theme', 'etudiant', 'matricule', 'entreprise', 'periode', 'encadreur_academique', 'encadreur_professionnel', 'annee_academique', 'annee'],
      required: ['departement', 'theme', 'etudiant', 'entreprise', 'periode', 'annee_academique'],
    },
    rapport_projet: {
      allowed: ['etablissement', 'departement', 'filiere', 'niveau', 'theme', 'membres', 'etudiant', 'matricule', 'encadreur', 'co_encadreur', 'annee_academique', 'annee'],
      required: ['departement', 'theme', 'membres', 'encadreur', 'annee_academique'],
    },
    memoire: {
      allowed: ['etablissement', 'universite', 'faculte', 'departement', 'filiere', 'specialite', 'niveau', 'diplome', 'option', 'theme', 'etudiant', 'matricule', 'encadreur', 'directeur', 'co_encadreur', 'co_directeur', 'laboratoire', 'date_soutenance', 'annee_academique', 'annee'],
      required: ['departement', 'theme', 'etudiant', 'encadreur', 'annee_academique'],
    },
  }

  const optionalNames = new Set(['co_encadreur', 'co_directeur', 'encadreur_professionnel', 'laboratoire', 'date_soutenance', 'matricule'])

  const rule = rules[docType]
  if (!rule) return fields

  let normalized = fields
    .map(field => {
      const next = { ...field }
      if (docType === 'expose' && next.name === 'matiere') next.name = 'ue'
      if (docType === 'expose' && next.name === 'ue') {
        next.label = 'UE'
        next.placeholder = next.placeholder || 'Ex: Analyse et conception des algorithmes'
      }
      if (docType === 'expose' && next.name === 'niveau') {
        next.label = 'Niveau'
        next.type = 'select'
        next.options = next.options?.filter(opt => /licence|master|doctorat/i.test(opt)) || ['Licence 1', 'Licence 2', 'Licence 3', 'Master 1', 'Master 2', 'Doctorat']
      }
      if ((docType === 'memoire' && next.name === 'directeur') || (docType === 'memoire' && next.name === 'encadreur')) {
        next.label = next.name === 'directeur' ? 'Directeur / Encadreur' : 'Directeur / Encadreur'
        next.placeholder = next.placeholder || 'Ex: Pr. NOM Prénom'
      }
      if (docType === 'memoire' && (next.name === 'co_encadreur' || next.name === 'co_directeur')) {
        next.label = next.name === 'co_directeur' ? 'Co-directeur / Co-encadreur' : 'Co-directeur / Co-encadreur'
        next.required = false
        next.placeholder = next.placeholder || 'Optionnel'
      }
      if (optionalNames.has(next.name)) next.required = false
      if (docType === 'rapport_projet' && next.name === 'encadreur') {
        next.label = 'Encadreur principal'
        next.placeholder = next.placeholder || 'Ex: Dr. NOM Prénom'
      }
      if (docType === 'rapport_projet' && next.name === 'co_encadreur') {
        next.label = 'Co-encadreur / deuxième encadreur'
        next.required = false
        next.placeholder = next.placeholder || 'Ex: Pr. NOM Prénom'
      }
      if (rule.required.includes(next.name)) next.required = true
      if (optionalNames.has(next.name)) next.required = false
      return next
    })
    .filter(field => field?.name && rule.allowed.includes(field.name))

  normalized = dedupeFields(normalized)

  const hasDepartement = normalized.some(f => f.name === 'departement')
  if (!hasDepartement) {
    normalized = [
      { name: 'departement', label: 'Département', type: 'text', required: true, placeholder: "Ex: Département d'Informatique" },
      ...normalized,
    ]
  }

  if (docType === 'expose') {
    normalized = ensureField(normalized, 'ue', { name: 'ue', label: 'UE', type: 'text', required: true, placeholder: 'Ex: Analyse et conception des algorithmes' }, 'niveau')
  }

  if (docType === 'rapport_projet') {
    normalized = ensureField(normalized, 'co_encadreur', { name: 'co_encadreur', label: 'Co-encadreur / deuxième encadreur', type: 'text', required: false, placeholder: 'Ex: Pr. NOM Prénom' }, 'encadreur')
  }

  return normalized
}

export function getDisplayNameFromMeta(meta = {}) {
  if (Array.isArray(meta.membres) && meta.membres.length > 0) {
    return meta.membres
      .map(member => member?.nom || member?.name || '')
      .filter(Boolean)
      .join(', ')
  }
  return meta.etudiant || meta.nom || meta.auteur || '—'
}

export function pickFirst(...values) {
  return values.find(v => v !== undefined && v !== null && String(v).trim() !== '') || ''
}

export function formatDuration(seconds) {
  const value = Number(seconds)
  if (!Number.isFinite(value) || value < 0) return '—'
  const total = Math.round(value)
  const min = Math.floor(total / 60)
  const sec = total % 60
  return `${String(min).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
}
