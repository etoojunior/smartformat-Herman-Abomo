import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, ArrowRight, CheckCircle, Eye, XCircle } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'
import { getForm } from '../services/api'
import { filterValuesByFields, mergeDetectedValues, normalizeFieldsForDocType } from '../utils/documentData'

const HIDDEN_META_KEYS = new Set(['type_projet', 'mode_realisation'])

const FALLBACK_LABELS = {
  titre: 'Titre du document', theme: 'Thème', etudiant: 'Étudiant / Auteur', encadreur: 'Encadreur', encadreur_academique: 'Encadreur académique', encadreur_professionnel: 'Encadreur professionnel', annee_academique: 'Année académique', annee: 'Année académique', filiere: 'Filière', departement: 'Département', departement_en: 'Department (anglais)', laboratoire: 'Laboratoire', diplome: 'Diplôme', option: 'Option', specialite: 'Spécialité', matricule: 'Matricule', entreprise: 'Entreprise', periode: 'Période du stage', date_lieu: 'Lieu et date', destinataire: 'Destinataire', objet: 'Objet', niveau: 'Niveau', groupe: 'Numéro du groupe', enseignant: 'Enseignant', ue: 'UE', matiere: 'UE', membres: 'Membres du groupe', grade_encadreur: "Grade de l'encadreur", co_encadreur: 'Co-encadreur / deuxième encadreur',
}

function getFieldLabel(field) {
  if (typeof field === 'string') return FALLBACK_LABELS[field] || field.replace(/_/g, ' ')
  return field.label || FALLBACK_LABELS[field.name] || field.name?.replace(/_/g, ' ') || field.name
}
function getFieldName(field) { return typeof field === 'string' ? field : field.name }
function isFieldRequired(field) { return typeof field === 'string' ? true : field.required !== false }
function normalizeMissing(docType, formFields, rawMissing) {
  const byName = new Map((formFields || []).map(f => [f.name, f]))
  const names = Array.isArray(rawMissing) ? rawMissing.map(getFieldName).filter(Boolean) : []
  const fromBackend = names.map(name => byName.get(name)).filter(Boolean)
  if (fromBackend.length > 0) return fromBackend
  return (formFields || []).filter(f => f.required !== false)
}

export function MissingFields() {
  const navigate = useNavigate()
  const { state: { documentType, extractedMeta, foundData, missingFields: rawMissing }, setFormDefinition, replaceFormData, setStep } = useWorkflow()
  const found = (extractedMeta && Object.keys(extractedMeta).length > 0) ? extractedMeta : (foundData && typeof foundData === 'object' && !Array.isArray(foundData) ? foundData : {})
  const foundEntries = Object.entries(found).filter(([key, v]) => !HIDDEN_META_KEYS.has(key) && v && typeof v === 'string' && v.trim() !== '')
  const [formFields, setFormFields] = useState([])
  const [autoGo, setAutoGo] = useState(false)

  useEffect(() => {
    let alive = true
    if (!documentType) return undefined
    setAutoGo(false)
    getForm(documentType)
      .then(def => {
        if (!alive) return
        const normalized = { ...def, fields: normalizeFieldsForDocType(documentType, def?.fields || []) }
        setFormDefinition(normalized)
        setFormFields(normalized.fields || [])
        replaceFormData(mergeDetectedValues(normalized.fields || [], found))
      })
      .catch(() => {
        if (!alive) return
        setFormFields([])
        replaceFormData({})
      })
    return () => { alive = false }
  }, [documentType])

  const missing = useMemo(() => normalizeMissing(documentType, formFields, rawMissing), [documentType, formFields, rawMissing])
  const requiredMissing = missing.filter(f => isFieldRequired(f) && !found[getFieldName(f)])
  const allGood = requiredMissing.length === 0

  useEffect(() => {
    if (allGood && foundEntries.length > 0) {
      setAutoGo(true)
      const t = setTimeout(() => { setStep(3); navigate('/configure') }, 1600)
      return () => clearTimeout(t)
    }
    return undefined
  }, [allGood, foundEntries.length])

  const handleConfigure = () => {
    if (formFields.length > 0) replaceFormData(filterValuesByFields(mergeDetectedValues(formFields, found), formFields))
    setStep(3)
    navigate('/configure')
  }
  const handleSkip = () => { setStep(4); navigate('/generate') }

  return (
    <PageContainer maxWidth="max-w-6xl">
      <PageHeader eyebrow="Vérification" title="Informations manquantes" subtitle="Les champs affichés correspondent uniquement au type choisi. Les anciens champs ne sont pas conservés." />
      <WorkflowStepper currentStep={2} />

      <div className={`mb-5 flex flex-col gap-4 rounded-[1.5rem] border p-5 sm:flex-row sm:items-center sm:justify-between ${allGood ? 'border-emerald-200 bg-emerald-50 dark:border-emerald-400/20 dark:bg-emerald-400/10' : 'border-amber-200 bg-amber-50 dark:border-amber-400/20 dark:bg-amber-400/10'}`}>
        <div className="flex items-start gap-4">
          <div className={`grid h-11 w-11 shrink-0 place-items-center rounded-2xl ${allGood ? 'bg-emerald-100 text-emerald-600 dark:bg-emerald-400/10 dark:text-emerald-300' : 'bg-amber-100 text-amber-600 dark:bg-amber-400/10 dark:text-amber-300'}`}>
            {allGood ? <CheckCircle size={20} /> : <AlertTriangle size={20} />}
          </div>
          <div>
            <p className={`text-sm font-black ${allGood ? 'text-emerald-800 dark:text-emerald-100' : 'text-amber-800 dark:text-amber-100'}`}>{allGood ? `${foundEntries.length} information(s) extraite(s) automatiquement` : `${requiredMissing.length} information(s) requise(s) manquante(s)`}</p>
            <p className={`mt-1 text-xs ${allGood ? 'text-emerald-700 dark:text-emerald-200' : 'text-amber-700 dark:text-amber-200'}`}>{allGood ? 'Vérifiez et complétez si nécessaire avant de générer.' : 'Complétez uniquement les champs utiles au type de document.'}</p>
          </div>
        </div>
        <Button variant="primary" size="sm" onClick={handleConfigure} rightIcon={<ArrowRight size={13} />}>{allGood ? 'Vérifier et configurer' : 'Compléter'}</Button>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="card p-5">
          <div className="mb-4 flex items-center justify-between gap-3">
            <h4 className="flex items-center gap-2 font-black text-slate-900 dark:text-white"><CheckCircle size={16} className="text-emerald-500" /> Détectées automatiquement</h4>
            <Badge variant="green">{foundEntries.length}</Badge>
          </div>
          <div className="space-y-2">
            {foundEntries.length > 0 ? foundEntries.map(([key, val]) => (
              <div key={key} className="rounded-2xl border border-slate-100 bg-slate-50/70 p-3 dark:border-white/5 dark:bg-white/5">
                <div className="mb-1 flex items-center justify-between gap-3">
                  <span className="text-xs font-black text-slate-700 dark:text-slate-200">{FALLBACK_LABELS[key] || key.replace(/_/g, ' ')}</span>
                  <Badge variant="green" dot className="text-[10px]">Détecté</Badge>
                </div>
                <p className="break-words text-xs leading-5 text-slate-500 dark:text-slate-400">{val}</p>
              </div>
            )) : <p className="rounded-2xl bg-slate-50 p-4 text-sm text-slate-500 dark:bg-white/5 dark:text-slate-400">Aucune information extraite automatiquement depuis votre document.</p>}
          </div>
        </div>

        <div className="card p-5">
          <div className="mb-4 flex items-center justify-between gap-3">
            <h4 className="flex items-center gap-2 font-black text-slate-900 dark:text-white">{allGood ? <Eye size={16} className="text-blue-500" /> : <XCircle size={16} className="text-red-500" />} {allGood ? 'À vérifier dans le formulaire' : 'À compléter'}</h4>
            <Badge variant={allGood ? 'blue' : 'red'}>{requiredMissing.length}</Badge>
          </div>
          {allGood ? (
            <div className="space-y-3">
              <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 dark:border-emerald-400/20 dark:bg-emerald-400/10">
                <div className="flex items-center gap-2 text-sm font-black text-emerald-700 dark:text-emerald-100"><CheckCircle size={16} /> Toutes les informations requises ont été trouvées.</div>
              </div>
              {autoGo && <div className="animate-fade-up rounded-2xl border border-blue-200 bg-blue-50 p-3 text-xs font-bold text-blue-700 dark:border-blue-400/20 dark:bg-blue-400/10 dark:text-blue-200">Redirection vers la configuration...</div>}
              <Button variant="primary" className="w-full" onClick={handleConfigure}>Vérifier maintenant</Button>
            </div>
          ) : (
            <div className="space-y-2">
              {requiredMissing.map((field) => {
                const name = getFieldName(field)
                const label = getFieldLabel(field)
                return (
                  <div key={name} className="flex items-center justify-between gap-3 rounded-2xl border border-red-100 bg-red-50/60 p-3 dark:border-red-400/20 dark:bg-red-400/10">
                    <span className="text-sm font-bold text-slate-700 dark:text-slate-100">{label}</span>
                    <Badge variant="red" dot>Manquant</Badge>
                  </div>
                )
              })}
              <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
                <Button variant="primary" onClick={handleConfigure} rightIcon={<ArrowRight size={14} />}>Compléter</Button>
                <Button variant="ghost" onClick={handleSkip}>Passer</Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  )
}
