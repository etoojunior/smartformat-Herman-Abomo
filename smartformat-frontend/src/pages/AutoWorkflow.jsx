import { useState, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Upload, Sparkles, CheckCircle, XCircle, Loader2,
  FileText, Download, RotateCcw, ChevronRight, AlertTriangle
} from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { DocumentPreview } from '../components/workflow/DocumentPreview'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'
import { useToast } from '../components/ui/Toast'
import { useLocalStorage } from '../hooks/useLocalStorage'
import {
  uploadDocument, detectSections, splitSections,
  improveSections, getMissingFields, getForm,
  generateDocument, downloadBlob
} from '../services/api'

// ─── Pipeline steps definition ───────────────────────────
const STEPS = [
  { id: 'upload',    label: 'Upload & extraction',         icon: '📄' },
  { id: 'detect',    label: 'Détection des sections',      icon: '🔍' },
  { id: 'split',     label: 'Découpage intelligent',       icon: '✂️' },
  { id: 'improve',   label: 'Amélioration IA',             icon: '✨' },
  { id: 'missing',   label: 'Analyse des informations',    icon: '📋' },
  { id: 'generate',  label: 'Génération DOCX',             icon: '⚡' },
]

const STATUS = { idle: 'idle', running: 'running', done: 'done', error: 'error' }

const ACCEPTED = ['.pdf', '.docx', '.doc', '.txt']
const MAX_SIZE = 20 * 1024 * 1024

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire', rapport_stage: 'Rapport de stage',
  rapport_projet: 'Rapport de projet', expose: 'Exposé académique', demande: 'Demande',
}

function formatSize(bytes) {
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + ' Ko'
  return (bytes / (1024 * 1024)).toFixed(1) + ' Mo'
}

// ─── Step indicator ───────────────────────────────────────
function StepRow({ step, status, message, index, isActive }) {
  return (
    <div className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300
      ${isActive ? 'bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-700/40' : ''}
      ${status === STATUS.done ? 'opacity-80' : ''}
      ${status === STATUS.idle ? 'opacity-40' : ''}
    `}>
      {/* Icon */}
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 text-sm transition-all duration-300
        ${status === STATUS.done ? 'bg-emerald-100 dark:bg-emerald-900/30' :
          status === STATUS.running ? 'step-active shadow-glow' :
          status === STATUS.error ? 'bg-red-100 dark:bg-red-900/30' :
          'bg-slate-100 dark:bg-slate-700'}
      `}>
        {status === STATUS.done && <CheckCircle size={15} className="text-emerald-500" />}
        {status === STATUS.running && <Loader2 size={15} className="text-white animate-spin" />}
        {status === STATUS.error && <XCircle size={15} className="text-red-500" />}
        {status === STATUS.idle && <span className="text-slate-400 dark:text-slate-500 text-xs font-mono">{index + 1}</span>}
      </div>

      {/* Label */}
      <div className="flex-1 min-w-0">
        <p className={`text-sm font-medium transition-colors duration-200
          ${status === STATUS.done ? 'text-slate-700 dark:text-slate-300' :
            status === STATUS.running ? 'text-indigo-700 dark:text-indigo-300' :
            status === STATUS.error ? 'text-red-600 dark:text-red-400' :
            'text-slate-400 dark:text-slate-600'}
        `}>
          {step.icon} {step.label}
        </p>
        {message && status !== STATUS.idle && (
          <p className={`text-xs mt-0.5 truncate
            ${status === STATUS.error ? 'text-red-500' : 'text-slate-400 dark:text-slate-500'}
          `}>
            {message}
          </p>
        )}
      </div>

      {/* Status badge */}
      {status === STATUS.done && <Badge variant="green" className="text-[10px] flex-shrink-0">✓</Badge>}
      {status === STATUS.error && <Badge variant="red" className="text-[10px] flex-shrink-0">Erreur</Badge>}
    </div>
  )
}

// ─── Drop zone ────────────────────────────────────────────
function DropZone({ onFile, disabled }) {
  const [drag, setDrag] = useState(false)
  const [fileErr, setFileErr] = useState('')
  const inputRef = useRef()

  const validate = (file) => {
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ACCEPTED.includes(ext)) return `Format non supporté (${ACCEPTED.join(', ')})`
    if (file.size > MAX_SIZE) return 'Fichier trop volumineux (max 20 Mo)'
    return null
  }

  const handle = (file) => {
    const err = validate(file)
    if (err) { setFileErr(err); return }
    setFileErr('')
    onFile(file)
  }

  return (
    <div>
      <div
        onDrop={(e) => { e.preventDefault(); setDrag(false); if (!disabled) handle(e.dataTransfer.files[0]) }}
        onDragOver={(e) => { e.preventDefault(); if (!disabled) setDrag(true) }}
        onDragLeave={() => setDrag(false)}
        onClick={() => !disabled && inputRef.current?.click()}
        className={`relative border-2 border-dashed rounded-2xl p-10 text-center transition-all duration-300 select-none
          ${disabled ? 'opacity-40 cursor-not-allowed' : 'cursor-pointer'}
          ${drag
            ? 'border-indigo-400 bg-indigo-50/60 dark:bg-indigo-900/20 scale-[1.01] shadow-glow'
            : 'border-slate-200 dark:border-slate-700 hover:border-indigo-300 dark:hover:border-indigo-600 hover:bg-slate-50/60 dark:hover:bg-slate-800/40'}
        `}
      >
        <input ref={inputRef} type="file" accept={ACCEPTED.join(',')} className="hidden"
          onChange={(e) => { if (e.target.files[0]) handle(e.target.files[0]) }} />

        <div className={`w-14 h-14 mx-auto rounded-2xl flex items-center justify-center mb-4 transition-all duration-300
          ${drag ? 'step-active shadow-glow-lg scale-110' : 'bg-indigo-100 dark:bg-indigo-900/40'}`}>
          <Upload size={24} className={drag ? 'text-white' : 'text-indigo-500'} />
        </div>
        <p className="font-display font-600 text-slate-800 dark:text-slate-200 text-lg mb-1">
          {drag ? 'Déposez ici !' : 'Glissez votre document'}
        </p>
        <p className="text-sm text-slate-400 dark:text-slate-500 mb-3">
          ou <span className="text-indigo-500 font-medium">parcourir les fichiers</span>
        </p>
        <div className="flex flex-wrap gap-1.5 justify-center">
          {ACCEPTED.map(e => (
            <span key={e} className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-700 text-xs text-slate-500 dark:text-slate-400 font-mono">
              {e.toUpperCase()}
            </span>
          ))}
        </div>
      </div>
      {fileErr && (
        <p className="mt-2 text-xs text-red-500 flex items-center gap-1">
          <AlertTriangle size={12} /> {fileErr}
        </p>
      )}
    </div>
  )
}

// ─── Main page ────────────────────────────────────────────
export function AutoWorkflow() {
  const navigate = useNavigate()
  const toast = useToast()
  const { state: wfState, setUpload, setSections, setSectionsContent,
    setImprovedSections, setMissingFields, setFormData, setGeneratedFilename } = useWorkflow()

  const [file, setFile] = useState(null)
  const [running, setRunning] = useState(false)
  const [globalStatus, setGlobalStatus] = useState('idle') // idle | running | done | error
  const [stepStatuses, setStepStatuses] = useState(() =>
    Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle]))
  )
  const [stepMessages, setStepMessages] = useState({})
  const [pipeline, setPipeline] = useState({}) // accumulated data
  const [blobData, setBlobData] = useState(null)
  const [filename, setFilename] = useState('')
  const [globalError, setGlobalError] = useState('')
  const [docs, setDocs] = useLocalStorage('smartformat-docs', [])

  // Preview state
  const [previewPhase, setPreviewPhase] = useState('idle')
  const [previewProgress, setPreviewProgress] = useState(0)

  const setStep = (id, status, message = '') => {
    setStepStatuses(prev => ({ ...prev, [id]: status }))
    if (message) setStepMessages(prev => ({ ...prev, [id]: message }))
  }

  const runPipeline = useCallback(async (selectedFile) => {
    setRunning(true)
    setGlobalStatus('running')
    setGlobalError('')
    setPreviewPhase('analyzing')
    setPreviewProgress(0)
    setBlobData(null)
    // Reset all steps
    setStepStatuses(Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle])))
    setStepMessages({})

    const data = {}

    try {
      // ── STEP 1: Upload ──────────────────────────────────
      setStep('upload', STATUS.running, 'Extraction du texte...')
      const uploadResult = await uploadDocument(selectedFile, (p) => setPreviewProgress(p * 0.1))
      
      // Utiliser raw_text (texte complet) et non preview (tronqué à 500 chars)
      data.text = uploadResult.raw_text || uploadResult.preview || ''
      data.documentType = uploadResult.document_type
      data.textLength = uploadResult.text_length

      // Récupérer les métadonnées et champs manquants retournés directement par /api/upload
      data.extractedMeta = uploadResult.extracted_meta || {}
      data.missingFieldsFromUpload = uploadResult.missing_fields || []

      setStep('upload', STATUS.done, `${DOC_TYPE_NAMES[data.documentType] || data.documentType} • ${(data.textLength/1000).toFixed(1)}k car.`)
      setUpload({ file: selectedFile, text: data.text, documentType: data.documentType, textLength: data.textLength, preview: uploadResult.preview })
      setPreviewProgress(15)

      // ── STEP 2: Detect sections ─────────────────────────
      setStep('detect', STATUS.running, 'Analyse de la structure...')
      const detectResult = await detectSections(data.text)
      data.sections = detectResult.sections || []
      setStep('detect', STATUS.done, `${data.sections.length} section(s) détectée(s)`)
      setSections(data.sections)
      setPreviewProgress(30)

      // ── STEP 3: Split sections ──────────────────────────
      setStep('split', STATUS.running, 'Découpage en cours...')
      const splitResult = await splitSections(data.text, data.sections)
      data.sectionsContent = splitResult.sections_content || {}
      
      // Sync sections array with the normalized snake_case keys from the backend
      data.sections = Object.keys(data.sectionsContent)
      setSections(data.sections)
      
      setStep('split', STATUS.done, `${Object.keys(data.sectionsContent).length} section(s) découpée(s)`)
      setSectionsContent(data.sectionsContent)
      setPreviewPhase('building')
      setPreviewProgress(45)

      // ── STEP 4: Improve ─────────────────────────────────
      setStep('improve', STATUS.running, 'Réécriture académique par IA...')
      const improveResult = await improveSections(data.sectionsContent)
      data.improved = improveResult.improved_sections || improveResult || data.sectionsContent
      setStep('improve', STATUS.done, 'Toutes les sections améliorées')
      setImprovedSections(data.improved)
      setPreviewPhase('formatting')
      setPreviewProgress(65)

      // ── STEP 5: Missing fields ─────────────────────────────
      setStep('missing', STATUS.running, 'Détection des informations...')
      let coverData = data.extractedMeta || {}
      try {
        // /api/upload a déjà extrait les métadonnées via IA.
        // On utilise extracted_meta directement sans rappeler l'IA.
        const missingFields = data.missingFieldsFromUpload || []
        const missingCount = missingFields.length

        // Nettoyer coverData : garder seulement les valeurs non-nulles
        coverData = Object.fromEntries(
          Object.entries(data.extractedMeta || {}).filter(([, v]) => v !== null && v !== undefined && v !== '')
        )
        data.coverData = coverData

        setStep('missing', STATUS.done, `${Object.keys(coverData).length} trouvé(s) • ${missingCount} manquant(s)`)
        setMissingFields({ found: data.extractedMeta, missing_fields: missingFields })
        setFormData(coverData)
      } catch {
        data.coverData = coverData
        setStep('missing', STATUS.done, 'Génération sans métadonnées détectées')
      }
      setPreviewProgress(80)

      // ── STEP 6: Generate ────────────────────────────────────
      setStep('generate', STATUS.running, 'Export DOCX en cours...')
      setPreviewPhase('generating')

      // Fusionner : métadonnées extraites par IA + ce que le user a saisi (wfState.formData)
      // wfState.formData contient les champs que l'user a complété manuellement
      const meta = {
        ...data.coverData,          // ce que l'IA a extrait du document
        ...wfState.formData,        // ce que l'utilisateur a rempli dans le formulaire
        header_style: data.documentType === 'memoire' ? 'memoire' : 'standard',
      }

      // Safe filename from title or doc type
      const safeFilename = (meta.titre || meta.theme || data.documentType || 'document')
        .replace(/[^a-zA-Z0-9_\- ]/g, '')
        .trim()
        .replace(/ /g, '_')
        .slice(0, 60) || 'document'

      const response = await generateDocument({
        document_type: data.documentType,
        meta,
        sections_content: data.improved,
        filename: safeFilename,
      })

      const disposition = response.headers?.['content-disposition'] || ''
      const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/)
      const fname = match
        ? match[1].replace(/['"]/g, '')
        : `SmartFormat_${data.documentType}_${Date.now()}.docx`

      setBlobData(response.data)
      setFilename(fname)
      setGeneratedFilename(fname)
      setStep('generate', STATUS.done, fname)
      setPreviewPhase('done')
      setPreviewProgress(100)

      // Save to history
      setDocs(prev => [{
        filename: fname,
        documentType: data.documentType,
        date: new Date().toISOString(),
        sectionsCount: data.sections.length,
      }, ...prev.slice(0, 19)])

      setPipeline(data)
      setGlobalStatus('done')
      toast('Document généré avec succès !', 'success')

    } catch (err) {
      const failedStep = STEPS.find(s => stepStatuses[s.id] === STATUS.running)
      if (failedStep) setStep(failedStep.id, STATUS.error, err.message)
      setGlobalError(err.message)
      setGlobalStatus('error')
      setPreviewPhase('idle')
      toast(err.message, 'error')
    } finally {
      setRunning(false)
    }
  }, [])

  const handleFile = (f) => {
    setFile(f)
    setGlobalStatus('idle')
    setGlobalError('')
    setBlobData(null)
    setPreviewPhase('idle')
    setPreviewProgress(0)
    setStepStatuses(Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle])))
  }

  const handleDownload = () => {
    if (blobData && filename) downloadBlob(blobData, filename)
  }

  const handleReset = () => {
    setFile(null)
    setGlobalStatus('idle')
    setGlobalError('')
    setBlobData(null)
    setPreviewPhase('idle')
    setPreviewProgress(0)
    setStepStatuses(Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle])))
    setStepMessages({})
    setPipeline({})
  }

  const doneCount = Object.values(stepStatuses).filter(s => s === STATUS.done).length
  const totalSteps = STEPS.length

  return (
    <div className="min-h-[calc(100vh-4rem)] flex flex-col">
      <div className="max-w-6xl mx-auto w-full px-6 py-8 flex flex-col gap-6 flex-1">

        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-display font-700 text-slate-900 dark:text-white flex items-center gap-2">
              <Sparkles size={22} className="text-indigo-500" />
              Génération automatique
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
              Uploadez votre document — l'IA s'occupe du reste
            </p>
          </div>
          {globalStatus === 'done' && (
            <Button variant="ghost" size="sm" onClick={handleReset} leftIcon={<RotateCcw size={15} />}>
              Nouveau document
            </Button>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6 flex-1">

          {/* ── Left panel ─────────────────────────────── */}
          <div className="lg:col-span-2 flex flex-col gap-4">

            {/* Drop zone — shown when idle */}
            {globalStatus === 'idle' && (
              <div className="card p-5">
                <DropZone onFile={handleFile} disabled={running} />
                {file && (
                  <div className="mt-4 flex items-center gap-3 px-4 py-3 rounded-xl bg-slate-50 dark:bg-slate-700/40 animate-fade-up">
                    <FileText size={18} className="text-indigo-400 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-800 dark:text-slate-200 truncate">{file.name}</p>
                      <p className="text-xs text-slate-400 dark:text-slate-500">{formatSize(file.size)}</p>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* File info — shown during / after processing */}
            {(running || globalStatus === 'done' || globalStatus === 'error') && file && (
              <div className="card p-4 flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-indigo-100 dark:bg-indigo-900/30 flex items-center justify-center flex-shrink-0">
                  <FileText size={18} className="text-indigo-500" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-800 dark:text-slate-200 truncate">{file.name}</p>
                  <p className="text-xs text-slate-400 dark:text-slate-500">
                    {pipeline.documentType ? DOC_TYPE_NAMES[pipeline.documentType] : formatSize(file.size)}
                  </p>
                </div>
                {pipeline.documentType && (
                  <Badge variant="indigo" className="text-[10px] flex-shrink-0">
                    {DOC_TYPE_NAMES[pipeline.documentType]}
                  </Badge>
                )}
              </div>
            )}

            {/* Pipeline steps */}
            <div className="card p-3">
              <div className="flex items-center justify-between px-2 mb-2">
                <span className="text-xs font-600 uppercase tracking-wider text-slate-400 dark:text-slate-500">
                  Pipeline IA
                </span>
                {running && (
                  <span className="text-xs text-indigo-500 font-medium animate-pulse">
                    {doneCount}/{totalSteps} étapes
                  </span>
                )}
                {globalStatus === 'done' && (
                  <span className="text-xs text-emerald-500 font-medium">
                    ✓ Complété
                  </span>
                )}
              </div>

              {/* Overall progress bar */}
              {(running || globalStatus === 'done') && (
                <div className="mx-2 mb-3">
                  <div className="w-full h-1.5 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-700 ${globalStatus === 'done' ? 'bg-emerald-500' : 'progress-shimmer'}`}
                      style={{ width: `${(doneCount / totalSteps) * 100}%` }}
                    />
                  </div>
                </div>
              )}

              <div className="flex flex-col gap-0.5">
                {STEPS.map((step, i) => (
                  <StepRow
                    key={step.id}
                    step={step}
                    status={stepStatuses[step.id]}
                    message={stepMessages[step.id]}
                    index={i}
                    isActive={stepStatuses[step.id] === STATUS.running}
                  />
                ))}
              </div>
            </div>

            {/* CTA */}
            <div className="flex flex-col gap-2">
              {globalStatus === 'idle' && (
                <Button
                  variant="primary" size="xl"
                  onClick={() => file && runPipeline(file)}
                  disabled={!file}
                  leftIcon={<Sparkles size={20} />}
                  className="w-full justify-center"
                >
                  Formater avec l'IA
                </Button>
              )}

              {globalStatus === 'done' && (
                <>
                  <Button
                    variant="success" size="lg"
                    onClick={handleDownload}
                    leftIcon={<Download size={18} />}
                    className="w-full justify-center bg-emerald-500 hover:bg-emerald-600 text-white"
                  >
                    Télécharger le DOCX
                  </Button>
                  <Button
                    variant="secondary" size="md"
                    onClick={handleReset}
                    leftIcon={<RotateCcw size={16} />}
                    className="w-full justify-center"
                  >
                    Nouveau document
                  </Button>
                </>
              )}

              {globalStatus === 'error' && (
                <>
                  <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-700/50 text-red-600 dark:text-red-400 text-sm">
                    <XCircle size={15} className="flex-shrink-0 mt-0.5" />
                    <span className="text-xs leading-relaxed">{globalError}</span>
                  </div>
                  <Button
                    variant="primary" size="md"
                    onClick={() => file && runPipeline(file)}
                    leftIcon={<RotateCcw size={16} />}
                    className="w-full justify-center"
                  >
                    Réessayer
                  </Button>
                </>
              )}
            </div>

            {/* Stats after done */}
            {globalStatus === 'done' && pipeline.sections && (
              <div className="card p-4">
                <div className="grid grid-cols-3 gap-3 text-center">
                  {[
                    { label: 'Sections', value: pipeline.sections.length },
                    { label: 'Type', value: DOC_TYPE_NAMES[pipeline.documentType]?.split(' ')[0] || '—' },
                    { label: 'Format', value: 'DOCX' },
                  ].map(({ label, value }) => (
                    <div key={label}>
                      <p className="text-base font-display font-700 text-slate-900 dark:text-white">{value}</p>
                      <p className="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">{label}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* ── Right panel: live preview ───────────────── */}
          <div className="lg:col-span-3">
            <div className="card p-5 h-full flex flex-col">
              <div className="flex items-center gap-2 mb-4 flex-shrink-0">
                <div className={`w-2 h-2 rounded-full flex-shrink-0 transition-colors duration-300
                  ${previewPhase === 'done' ? 'bg-emerald-400' :
                    previewPhase === 'idle' ? 'bg-slate-300 dark:bg-slate-600' :
                    'bg-indigo-400 animate-pulse'}`}
                />
                <span className="font-medium text-slate-700 dark:text-slate-300 text-sm">
                  Aperçu IA en direct
                </span>
                {running && (
                  <div className="flex gap-0.5 ml-auto">
                    {[0, 1, 2].map(i => (
                      <div key={i} className="w-1 h-1 rounded-full bg-indigo-400 animate-bounce"
                        style={{ animationDelay: `${i * 150}ms` }} />
                    ))}
                  </div>
                )}
                {globalStatus === 'done' && (
                  <Badge variant="green" className="ml-auto text-[10px]">Prêt</Badge>
                )}
              </div>

              <div className="flex-1 min-h-0">
                <DocumentPreview
                  documentType={pipeline.documentType}
                  meta={pipeline.coverData || {}}
                  sections={pipeline.sections || []}
                  sectionsContent={pipeline.improved || {}}
                  isGenerating={running && (previewPhase === 'building' || previewPhase === 'formatting' || previewPhase === 'generating')}
                  progress={previewProgress}
                  phase={previewPhase}
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
