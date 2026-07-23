import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowRight, BriefcaseBusiness, CheckCircle, FileCheck2, FileText, GraduationCap, Layers3, RefreshCw, Send, Upload as UploadIcon } from 'lucide-react'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { ProgressBar } from '../components/ui/ProgressBar'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { useWorkflow } from '../context/WorkflowContext'
import { useToast } from '../components/ui/Toast'
import { processDocument } from '../services/api'
import { formatDuration } from '../utils/documentData'

const DOC_TYPES = [
  { value: 'memoire', label: 'Mémoire', desc: 'Travail académique long', icon: GraduationCap },
  { value: 'rapport_stage', label: 'Rapport de stage', desc: 'Stage, structure, encadreurs', icon: BriefcaseBusiness },
  { value: 'rapport_projet', label: 'Rapport de projet', desc: 'Projet individuel ou groupe', icon: Layers3 },
  { value: 'expose', label: 'Exposé académique', desc: 'Travail universitaire court', icon: FileCheck2 },
  { value: 'demande', label: 'Demande administrative', desc: 'Courrier administratif', icon: Send },
]

const ANALYSIS_STEPS = [
  { min: 0, label: 'Préparation du fichier' },
  { min: 18, label: 'Transmission du fichier' },
  { min: 38, label: 'Lecture du document' },
  { min: 58, label: 'Analyse des sections' },
  { min: 76, label: 'Extraction des informations' },
  { min: 90, label: 'Préparation du formulaire' },
  { min: 100, label: 'Analyse terminée' },
]

const ACCEPTED = [ '.docx']
const MAX_MB = 50

function fmtSize(b) {
  return b < 1024 * 1024 ? `${(b / 1024).toFixed(0)} Ko` : `${(b / (1024 * 1024)).toFixed(1)} Mo`
}

function getAnalysisStep(progress) {
  return [...ANALYSIS_STEPS].reverse().find(step => progress >= step.min)?.label || ANALYSIS_STEPS[0].label
}

function extractBackendSeconds(data, fallbackSeconds) {
  const raw = data && (data.processing_time_seconds || data.processing_time || data.duration_seconds)
  const value = Number(raw)
  return Number.isFinite(value) && value >= 0 ? value : fallbackSeconds
}

export function Upload() {
  const navigate = useNavigate()
  const toast = useToast()
  const { setUpload, setSections, setSectionDetails, setSectionsContent, setVisualManifest, setStep, setTimings, reset } = useWorkflow()
  const [drag, setDrag] = useState(false)
  const [file, setFile] = useState(null)
  const [fileErr, setFileErr] = useState('')
  const [docType, setDocType] = useState('')
  const [loading, setLoading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [analysisProgress, setAnalysisProgress] = useState(0)
  const [analysisElapsed, setAnalysisElapsed] = useState(0)
  const [backendWaiting, setBackendWaiting] = useState(false)
  const inputRef = useRef(null)
  const progressTimerRef = useRef(null)

  const selectedType = useMemo(() => DOC_TYPES.find(d => d.value === docType), [docType])
  const currentStepLabel = getAnalysisStep(analysisProgress)

  useEffect(() => () => {
    if (progressTimerRef.current) clearInterval(progressTimerRef.current)
  }, [])

  const validateFile = (f) => {
    if (!f) return 'Aucun fichier sélectionné.'
    const ext = `.${f.name.split('.').pop().toLowerCase()}`
    if (!ACCEPTED.includes(ext)) return `Format non supporté. Acceptés : ${ACCEPTED.join(', ')}`
    if (f.size > MAX_MB * 1024 * 1024) return `Fichier trop volumineux (max ${MAX_MB} Mo)`
    return null
  }

  const pickFile = useCallback((f) => {
    const err = validateFile(f)
    if (err) { setFileErr(err); return }
    reset()
    setFileErr('')
    setUploadProgress(0)
    setAnalysisProgress(0)
    setAnalysisElapsed(0)
    setBackendWaiting(false)
    setDocType('')
    setFile(f)
  }, [reset])

  const startEstimatedProgress = (startedAt) => {
    if (progressTimerRef.current) clearInterval(progressTimerRef.current)
    progressTimerRef.current = setInterval(() => {
      const seconds = (performance.now() - startedAt) / 1000
      setAnalysisElapsed(seconds)
      setAnalysisProgress(prev => {
        if (prev >= 98) return 98
        const increment = seconds < 5 ? 2.4 : seconds < 12 ? 1.25 : 0.45
        return Math.min(98, prev + increment)
      })
    }, 350)
  }

  const stopEstimatedProgress = (finalProgress = 100) => {
    if (progressTimerRef.current) clearInterval(progressTimerRef.current)
    progressTimerRef.current = null
    setAnalysisProgress(finalProgress)
  }

  const handleAnalyze = async () => {
    if (!file) { toast('Sélectionnez un fichier d’abord', 'warning'); return }
    if (!docType) { toast('Sélectionnez obligatoirement le type de document', 'warning'); return }

    const startedAt = performance.now()
    setLoading(true)
    setUploadProgress(0)
    setAnalysisProgress(1)
    setAnalysisElapsed(0)
    setBackendWaiting(false)
    startEstimatedProgress(startedAt)

    try {
      const data = await processDocument(file, docType, (p) => {
        const normalizedUpload = Math.max(0, Math.min(100, Number(p) || 0))
        setUploadProgress(normalizedUpload)
        setAnalysisProgress(prev => Math.max(prev, Math.min(36, Math.round(normalizedUpload * 0.36))))
        if (normalizedUpload >= 100) setBackendWaiting(true)
      })

      const clientSeconds = (performance.now() - startedAt) / 1000
      const analysisSeconds = extractBackendSeconds(data, clientSeconds)
      stopEstimatedProgress(100)
      setAnalysisElapsed(analysisSeconds)
      setTimings({ analysisSeconds })

      const sections = data.sections_content || data.sectionsContent || data.sections_map || {}
      const detectedSections = data.detected_sections || data.sections || data.section_keys || data.detectedSections || Object.keys(sections)
      const sectionDetails = data.section_details || data.sections_details || data.section_manifest || data.sections_manifest || data.sectionDetails || []
      const visualManifest = data.visual_manifest || data.visualManifest || data.media_manifest || data.illustration_manifest || data.visual_objects || {}
      setUpload({
        file,
        filename: data.filename || file.name,
        originalFilename: data.original_filename || data.filename || file.name,
        text: data.preview || '',
        documentType: data.document_type || docType,
        textLength: data.text_length || 0,
        preview: data.preview || '',
        extractedMeta: data.extracted_meta || data.extractedMeta || data.meta || {},
        missingFields: data.missing_fields || data.recommended_missing_fields || data.missingFields || [],
        filePath: data.file_path || data.filePath || data.source_file_path || data.sourceFilePath || '',
        sourceFilePath: data.source_file_path || data.sourceFilePath || data.file_path || data.filePath || '',
        documentSessionId: data.document_session_id || data.documentSessionId || data.session_id || data.sessionId || '',
        detectedSections,
        sectionDetails,
        sectionsContent: sections,
        visualManifest,
        timings: { analysisSeconds },
      })
      setSections(detectedSections)
      setSectionDetails(sectionDetails)
      setSectionsContent(sections)
      setVisualManifest(visualManifest)
      setStep(1)
      navigate('/analyze')
    } catch (err) {
      stopEstimatedProgress(Math.max(analysisProgress, 1))
      toast(err.message || 'Erreur lors du traitement du fichier', 'error')
      setLoading(false)
      setBackendWaiting(false)
    }
  }

  return (
    <PageContainer maxWidth="max-w-5xl">
      <PageHeader
        eyebrow="Nouveau traitement"
        title="Importer un document"
        subtitle="Déposez le fichier, choisissez obligatoirement son type, puis lancez l’analyse backend."
      />
      <WorkflowStepper currentStep={0} />

      <div className="mx-auto flex max-w-3xl flex-col gap-4">
        <div
          onDrop={(e) => { e.preventDefault(); setDrag(false); if (!loading) pickFile(e.dataTransfer.files[0]) }}
          onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
          onDragLeave={() => setDrag(false)}
          onClick={() => !loading && inputRef.current?.click()}
          className={`cursor-pointer rounded-[1.5rem] border-2 border-dashed text-center transition-all duration-300 ${file ? 'p-5 sm:p-6' : 'p-7 sm:p-9'} ${drag ? 'scale-[1.01] border-blue-400 bg-blue-50 shadow-lg shadow-blue-500/10 dark:border-blue-300 dark:bg-blue-400/10' : 'border-slate-300 bg-white/85 hover:border-blue-300 hover:bg-blue-50/40 dark:border-slate-600/80 dark:bg-slate-900/75 dark:hover:border-blue-400/45 dark:hover:bg-blue-400/10'}`}
        >
          <input ref={inputRef} type="file" accept={ACCEPTED.join(',')} className="hidden" onChange={e => e.target.files[0] && pickFile(e.target.files[0])} />
          <div className="flex flex-col items-center gap-3">
            <div className={`grid h-14 w-14 place-items-center rounded-2xl transition-colors duration-300 ${drag ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/25' : 'bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300'}`}>
              <UploadIcon size={25} />
            </div>
            <div>
              <p className="text-base font-black text-slate-950 dark:text-white">{file ? 'Changer le document importé' : 'Glissez-déposez votre document ici'}</p>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">ou <span className="font-black text-blue-600 dark:text-blue-300">cliquez pour parcourir</span></p>
            </div>
            {!file && (
              <>
                <div className="flex flex-wrap items-center justify-center gap-2">
                  {['DOCX'].map(f => <Badge key={f} variant="blue">{f}</Badge>)}
                </div>
                <p className="text-xs text-slate-400 dark:text-slate-500">Taille max. : {MAX_MB} Mo</p>
              </>
            )}
          </div>
        </div>

        {fileErr && <p className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-bold text-red-600 dark:border-red-400/20 dark:bg-red-400/10 dark:text-red-200">{fileErr}</p>}

        {file && (
          <div className="animate-fade-up space-y-4">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50/90 p-3 dark:border-emerald-400/20 dark:bg-emerald-400/10">
              <div className="flex items-center gap-3">
                <FileText size={18} className="shrink-0 text-blue-600 dark:text-blue-300" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-black text-slate-800 dark:text-slate-100">{file.name}</p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">{fmtSize(file.size)}</p>
                </div>
                {selectedType ? <Badge variant="green" dot>{selectedType.label}</Badge> : <Badge variant="amber" dot>Type requis</Badge>}
              </div>

              {!selectedType && (
                <div className="mt-3 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-bold text-amber-700 dark:border-amber-400/20 dark:bg-amber-400/10 dark:text-amber-200">
                  <AlertCircle size={14} className="shrink-0" />
                  Sélectionnez le type de document pour afficher le bouton d’analyse.
                </div>
              )}

              {selectedType && !loading && (
                <Button onClick={handleAnalyze} className="mt-3 w-full" size="lg" rightIcon={<ArrowRight size={15} />}>
                  Analyser maintenant
                </Button>
              )}

              {loading && (
                <div className="mt-3 rounded-2xl border border-blue-100 bg-blue-50/70 p-3 dark:border-blue-400/15 dark:bg-blue-400/10">
                  <div className="mb-2 flex items-center justify-between gap-3 text-xs font-black text-blue-700 dark:text-blue-200">
                    <span className="inline-flex items-center gap-2">
                      <RefreshCw size={13} className="animate-spin" /> {currentStepLabel}
                    </span>
                    <span className="font-mono">{formatDuration(analysisElapsed)}</span>
                  </div>
                  <ProgressBar value={analysisProgress} label={`Analyse en cours — ${Math.round(analysisProgress)}%`} animated />
                  <div className="mt-2 text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    {backendWaiting ? 'Le backend analyse les sections et prépare les informations de couverture.' : `Transmission : ${uploadProgress}%`}
                  </div>
                </div>
              )}
            </div>

            <div className="card p-4 sm:p-5">
              <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h3 className="text-sm font-black text-slate-950 dark:text-white">Type de document <span className="text-red-500">*</span></h3>
                  <p className="mt-0.5 text-xs leading-5 text-slate-500 dark:text-slate-400">Cliquez directement sur le type. Le choix est envoyé au backend sans modifier les appels API.</p>
                </div>
                <Badge variant={selectedType ? 'green' : 'amber'} dot>{selectedType ? 'Type sélectionné' : 'Obligatoire'}</Badge>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {DOC_TYPES.map(d => {
                  const Icon = d.icon
                  const active = docType === d.value
                  return (
                    <button
                      key={d.value}
                      type="button"
                      disabled={loading}
                      onClick={() => setDocType(d.value)}
                      className={`group relative overflow-hidden rounded-2xl border p-4 text-left transition-all duration-300 disabled:cursor-not-allowed disabled:opacity-70 ${active ? 'border-blue-400 bg-blue-50 shadow-lg shadow-blue-600/10 dark:border-blue-300/50 dark:bg-blue-400/10' : 'border-slate-200 bg-white/75 hover:-translate-y-0.5 hover:border-blue-200 hover:bg-blue-50/60 dark:border-slate-700 dark:bg-white/5 dark:hover:border-blue-400/30 dark:hover:bg-blue-400/10'}`}
                    >
                      <div className="flex items-start gap-3">
                        <div className={`grid h-11 w-11 shrink-0 place-items-center rounded-2xl transition-colors ${active ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20' : 'bg-slate-50 text-blue-600 group-hover:bg-blue-600 group-hover:text-white dark:bg-white/10 dark:text-blue-300'}`}>
                          <Icon size={19} />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-sm font-black text-slate-900 dark:text-white">{d.label}</span>
                            {active && <CheckCircle size={16} className="shrink-0 text-blue-600 dark:text-blue-300" />}
                          </div>
                          <p className="mt-1 text-xs leading-5 text-slate-500 dark:text-slate-400">{d.desc}</p>
                          {active && <span className="mt-3 inline-flex rounded-full bg-blue-600 px-2.5 py-1 text-[10px] font-black uppercase tracking-wider text-white">Sélectionné</span>}
                        </div>
                      </div>
                    </button>
                  )
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </PageContainer>
  )
}
