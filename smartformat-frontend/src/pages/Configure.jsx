import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, CheckCircle, FileText, Info } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { ProgressBar } from '../components/ui/ProgressBar'
import { Badge } from '../components/ui/Badge'
import { DynamicForm } from '../components/workflow/DynamicForm'
import { useWorkflow } from '../context/WorkflowContext'
import { useToast } from '../components/ui/Toast'
import { filterValuesByFields, getDisplaySectionEntries, getSectionDisplayLabel, getSectionSnippet, getVisualStats, mergeDetectedValues, normalizeFieldsForDocType } from '../utils/documentData'

const FALLBACK_FORMS = {
  memoire: {
    title: 'Mémoire',
    fields: [
      { name: 'departement', label: 'Département', type: 'text', required: true, placeholder: "Ex: Département d'Informatique" },
      { name: 'theme', label: 'Thème du mémoire', type: 'text', required: true, placeholder: 'Ex: Conception d\'une plateforme...' },
      { name: 'diplome', label: 'Diplôme', type: 'text', required: true, placeholder: 'Ex: Master en Informatique' },
      { name: 'option', label: 'Option', type: 'text', required: false, placeholder: 'Ex: Génie Logiciel' },
      { name: 'specialite', label: 'Spécialité', type: 'text', required: false, placeholder: 'Ex: Intelligence Artificielle' },
      { name: 'etudiant', label: 'Étudiant', type: 'text', required: true, placeholder: 'Ex: MBOUMBA Jean Calvin' },
      { name: 'matricule', label: 'Matricule', type: 'text', required: false, placeholder: 'Ex: 22U00001' },
      { name: 'encadreur', label: 'Encadreur', type: 'text', required: true, placeholder: 'Ex: Dr. EYANGO Pierre' },
      { name: 'grade_encadreur', label: "Grade de l'encadreur", type: 'text', required: false, placeholder: 'Ex: Maître de Conférences' },
      { name: 'annee_academique', label: 'Année académique', type: 'text', required: true, placeholder: 'Ex: 2025-2026' },
    ],
  },
  rapport_stage: {
    title: 'Rapport de stage',
    fields: [
      { name: 'departement', label: 'Département', type: 'text', required: true, placeholder: "Ex: Département d'Informatique" },
      { name: 'filiere', label: 'Filière', type: 'text', required: false, placeholder: 'Ex: TIC' },
      { name: 'niveau', label: 'Niveau', type: 'text', required: false, placeholder: 'Ex: Licence 3' },
      { name: 'theme', label: 'Thème', type: 'text', required: true, placeholder: 'Ex: Développement d’une application...' },
      { name: 'etudiant', label: 'Étudiant', type: 'text', required: true, placeholder: 'Ex: MBOUMBA Jean Calvin' },
      { name: 'matricule', label: 'Matricule', type: 'text', required: false, placeholder: 'Ex: 22U00001' },
      { name: 'entreprise', label: "Entreprise d'accueil", type: 'text', required: true, placeholder: 'Ex: CAMTEL' },
      { name: 'periode', label: 'Période du stage', type: 'text', required: true, placeholder: 'Ex: Juin - Août 2025' },
      { name: 'encadreur_academique', label: 'Encadreur académique', type: 'text', required: false, placeholder: 'Ex: Dr. EYANGO Pierre' },
      { name: 'encadreur_professionnel', label: 'Encadreur professionnel', type: 'text', required: false, placeholder: 'Ex: M. NGONO' },
      { name: 'annee_academique', label: 'Année académique', type: 'text', required: true, placeholder: 'Ex: 2025-2026' },
    ],
  },
  rapport_projet: {
    title: 'Rapport de projet',
    fields: [
      { name: 'departement', label: 'Département', type: 'text', required: true, placeholder: "Ex: Département d'Informatique" },
      { name: 'filiere', label: 'Filière', type: 'text', required: false, placeholder: 'Ex: TIC' },
      { name: 'niveau', label: 'Niveau', type: 'text', required: false, placeholder: 'Ex: Licence 3' },
      { name: 'theme', label: 'Thème du projet', type: 'text', required: true, placeholder: 'Ex: Système intelligent de gestion...' },
      { name: 'membres', label: 'Membres du groupe', type: 'members_list', required: true, fields: [
        { name: 'nom', label: 'Nom et prénom', type: 'text' },
        { name: 'matricule', label: 'Matricule', type: 'text' },
      ]},
      { name: 'encadreur', label: 'Encadreur principal', type: 'text', required: true, placeholder: 'Ex: Dr. EYANGO Pierre' },
      { name: 'co_encadreur', label: 'Co-encadreur / deuxième encadreur', type: 'text', required: false, placeholder: 'Ex: Pr. NOM Prénom' },
      { name: 'annee_academique', label: 'Année académique', type: 'text', required: true, placeholder: 'Ex: 2025-2026' },
    ],
  },
  expose: {
    title: 'Exposé académique',
    fields: [
      { name: 'departement', label: 'Département', type: 'text', required: true, placeholder: "Ex: Département d'Informatique" },
      { name: 'ue', label: 'UE', type: 'text', required: true, placeholder: 'Ex: Analyse et conception des algorithmes' },
      { name: 'theme', label: 'Thème', type: 'text', required: true, placeholder: 'Ex: Les architectures serverless' },
      { name: 'niveau', label: 'Niveau', type: 'select', required: true, options: ['Licence 1', 'Licence 2', 'Licence 3', 'Master 1', 'Master 2', 'Doctorat'] },
      { name: 'filiere', label: 'Filière', type: 'text', required: false, placeholder: 'Ex: TIC' },
      { name: 'membres', label: 'Membres du groupe', type: 'members_list', required: true, fields: [
        { name: 'nom', label: 'Nom et prénom', type: 'text' },
        { name: 'matricule', label: 'Matricule', type: 'text' },
        { name: 'filiere', label: 'Filière', type: 'text' },
      ]},
      { name: 'enseignant', label: 'Enseignant', type: 'text', required: false, placeholder: 'Ex: Dr. KENGNI' },
      { name: 'annee_academique', label: 'Année académique', type: 'text', required: true, placeholder: 'Ex: 2025-2026' },
    ],
  },
  demande: {
    title: 'Demande administrative',
    fields: [
      { name: 'date_lieu', label: 'Lieu et date', type: 'text', required: true, placeholder: 'Ex: Ebolowa le 05 Mai 2026' },
      { name: 'etudiant', label: 'Nom et prénom', type: 'text', required: true, placeholder: 'Ex: MBOUMBA Jean Calvin' },
      { name: 'matricule', label: 'Matricule', type: 'text', required: false, placeholder: 'Ex: 22U00001' },
      { name: 'filiere', label: 'Filière', type: 'text', required: false, placeholder: 'Ex: TIC' },
      { name: 'niveau', label: 'Niveau', type: 'text', required: false, placeholder: 'Ex: Licence 3' },
      { name: 'email', label: 'Adresse email', type: 'text', required: false, placeholder: 'Ex: jean@email.com' },
      { name: 'tel', label: 'Téléphone', type: 'text', required: false, placeholder: 'Ex: 699730781' },
      { name: 'destinataire', label: 'Destinataire', type: 'text', required: true, placeholder: 'Ex: Monsieur le Doyen' },
      { name: 'objet', label: 'Objet', type: 'text', required: true, placeholder: 'Ex: Demande de soutenance' },
      { name: 'formule_appel', label: "Formule d'appel", type: 'text', required: false, placeholder: 'Ex: Monsieur le Doyen,' },
      { name: 'corps', label: 'Corps de la demande', type: 'textarea', required: true, placeholder: 'Rédigez votre demande...' },
      { name: 'formule_politesse', label: 'Formule de politesse', type: 'textarea', required: false, placeholder: "Dans l'attente d'une suite favorable..." },
      { name: 'pieces_jointes', label: 'Pièces jointes', type: 'textarea', required: false, placeholder: 'Ex:\nPhotocopie CNI\nReçu de paiement' },
      { name: 'signature', label: 'Signature', type: 'text', required: false, placeholder: 'Ex: MBOUMBA Jean Calvin' },
    ],
  },
}

export function Configure() {
  const navigate = useNavigate()
  const toast = useToast()
  const { state: { documentType, formDefinition, extractedMeta, formData, sectionsContent, detectedSections, sectionDetails, visualManifest }, replaceFormData, setStep } = useWorkflow()

  const rawFields = useMemo(() => (
    formDefinition?.fields?.length > 0 ? formDefinition.fields : (FALLBACK_FORMS[documentType]?.fields || FALLBACK_FORMS.memoire.fields)
  ), [formDefinition, documentType])
  const resolvedFields = useMemo(() => normalizeFieldsForDocType(documentType, rawFields), [documentType, rawFields])
  const resolvedTitle = formDefinition?.title || FALLBACK_FORMS[documentType]?.title || 'Document'
  const isBackendForm = formDefinition?.fields?.length > 0
  const displaySections = useMemo(() => getDisplaySectionEntries(sectionsContent, detectedSections, sectionDetails, { documentType, visualManifest }), [sectionsContent, detectedSections, sectionDetails, documentType, visualManifest])
  const visualStats = useMemo(() => getVisualStats(visualManifest, sectionsContent), [visualManifest, sectionsContent])

  const [values, setValues] = useState({})
  const [errors, setErrors] = useState({})

  useEffect(() => {
    const validPrevious = filterValuesByFields(formData, resolvedFields)
    const detected = mergeDetectedValues(resolvedFields, extractedMeta)
    setValues({ ...detected, ...validPrevious })
    setErrors({})
  }, [documentType, resolvedFields])

  const requiredFields = resolvedFields.filter(f => f.required !== false)
  const filledRequired = requiredFields.filter(f => {
    const v = values[f.name]
    if (Array.isArray(v)) return v.length > 0 && v.some(m => Object.values(m).some(Boolean))
    return v !== undefined && v !== null && v.toString().trim().length > 0
  })
  const progress = requiredFields.length > 0 ? Math.round((filledRequired.length / requiredFields.length) * 100) : 100
  const preFilledCount = resolvedFields.filter(f => {
    const v = values[f.name]
    return v && (Array.isArray(v) ? v.some(m => Object.values(m).some(Boolean)) : v.toString().trim().length > 0)
  }).length

  const validate = () => {
    const errs = {}
    requiredFields.forEach(f => {
      const v = values[f.name]
      const isEmpty = v === undefined || v === null || (Array.isArray(v) ? v.every(m => !Object.values(m).some(Boolean)) : v.toString().trim().length === 0)
      if (isEmpty) errs[f.name] = 'Ce champ est requis'
    })
    setErrors(errs)
    return Object.keys(errs).length === 0
  }

  const saveCleanValues = () => {
    const cleaned = filterValuesByFields(values, resolvedFields)
    replaceFormData(cleaned)
    return cleaned
  }

  const handleContinue = () => {
    if (!validate()) { toast('Veuillez remplir les champs obligatoires (*)', 'warning'); return }
    saveCleanValues()
    setStep(4)
    navigate('/generate')
  }
  const handleSkip = () => { saveCleanValues(); setStep(4); navigate('/generate') }

  return (
    <PageContainer maxWidth="max-w-6xl">
      <PageHeader eyebrow="Configuration" title="Configuration du document" subtitle="Vérifiez uniquement les informations utiles au type choisi. Les anciens champs des autres types sont supprimés automatiquement." />
      <WorkflowStepper currentStep={3} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="card p-5">
            <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div className="flex items-start gap-3">
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300"><Info size={18} /></div>
                <div>
                  <h3 className="font-black text-slate-900 dark:text-white">Informations de couverture</h3>
                  <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{resolvedTitle} {isBackendForm ? '— formulaire backend filtré' : '— formulaire local de secours'}</p>
                </div>
              </div>
              <Badge variant={isBackendForm ? 'green' : 'amber'}>{isBackendForm ? 'Backend' : 'Local'}</Badge>
            </div>
            <DynamicForm fields={resolvedFields} values={values} onChange={setValues} errors={errors} />
          </div>
        </div>

        <aside className="lg:col-span-1">
          <div className="card sticky top-24 p-5">
            <ProgressBar value={progress} label={`${filledRequired.length} / ${requiredFields.length} champs requis remplis`} className="mb-4" />
            {preFilledCount > 0 && <div className="mb-4 flex items-start gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-bold text-emerald-700 dark:border-emerald-400/20 dark:bg-emerald-400/10 dark:text-emerald-100"><CheckCircle size={14} className="shrink-0" /> {preFilledCount} champ(s) pré-rempli(s) depuis votre document.</div>}
            <Button variant="primary" size="lg" onClick={handleContinue} rightIcon={<ArrowRight size={15} />} className="w-full">Valider et générer</Button>
            <Button variant="ghost" size="sm" onClick={handleSkip} className="mt-2 w-full">Générer sans valider</Button>
            <div className="mt-4 border-t border-slate-100 pt-4 dark:border-white/5">
              <p className="text-xs font-black uppercase tracking-wider text-slate-400 dark:text-slate-500">Structure détectée</p>
              {displaySections.length > 0 ? (
                <div className="mt-2 space-y-2">
                  {displaySections.slice(0, 8).map(([key, value, detail]) => (
                    <div key={key} className="rounded-xl bg-slate-50 p-2 dark:bg-white/5">
                      <div className="flex items-center gap-2 text-xs font-black text-slate-700 dark:text-slate-200"><FileText size={12} /> {getSectionDisplayLabel(key, detail)}</div>
                      <p className="mt-1 line-clamp-2 text-[11px] leading-5 text-slate-500 dark:text-slate-400">{getSectionSnippet(value, 120)}</p>
                    </div>
                  ))}
                  <div className="grid grid-cols-2 gap-2 pt-2 text-[10px] font-black text-slate-500 dark:text-slate-400">
                    <span>{visualStats.figures} figures</span>
                    <span>{visualStats.tables} tableaux</span>
                    <span>{visualStats.images} images</span>
                    <span>{visualStats.excelObjects} Excel/OLE</span>
                  </div>
                </div>
              ) : <p className="mt-2 text-xs leading-6 text-slate-500 dark:text-slate-400">Aucune section exploitable détectée.</p>}
            </div>
          </div>
        </aside>
      </div>
    </PageContainer>
  )
}
