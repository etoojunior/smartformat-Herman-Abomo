import { useState, useRef, useCallback } from 'react'
import {
  Upload, Sparkles, CheckCircle, XCircle, Loader2,
  FileText, Download, RotateCcw, AlertTriangle,
  Search, Settings, Zap, FileCheck, ChevronRight,
  Plus, Trash2
} from 'lucide-react'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'
import { useToast } from '../components/ui/Toast'
import { useLocalStorage } from '../hooks/useLocalStorage'
import {
  processDocument,
  improveSections,
  generateDocument,
  downloadBlob
} from '../services/api'

// ─── Pipeline steps ───────────────────────────────────────
const STEPS = [
  { id: 'upload',    label: 'Upload & analyse structurelle', Icon: Upload },
  { id: 'improve',  label: 'Normalisation académique',      Icon: Sparkles },
  { id: 'params',   label: 'Informations manquantes',       Icon: Settings },
  { id: 'generate', label: 'Génération DOCX',               Icon: Zap },
]

const STATUS = { idle: 'idle', running: 'running', done: 'done', error: 'error' }

const ACCEPTED = ['.pdf', '.docx', '.doc', '.txt']
const MAX_SIZE = 20 * 1024 * 1024

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire',
  rapport_stage: 'Rapport de stage',
  rapport_projet: 'Rapport de projet',
  expose: 'Exposé académique',
  demande: 'Demande',
}

function formatSize(bytes) {
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + ' Ko'
  return (bytes / (1024 * 1024)).toFixed(1) + ' Mo'
}

// ─── Step row ─────────────────────────────────────────────
function StepRow({ step, status, message, index }) {
  const { Icon } = step
  return (
    <div className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300
      ${status === STATUS.running ? 'bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-700/40' : ''}
      ${status === STATUS.idle ? 'opacity-40' : ''}
    `}>
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-all duration-300
        ${status === STATUS.done ? 'bg-emerald-100 dark:bg-emerald-900/30' :
          status === STATUS.running ? 'step-active shadow-glow' :
          status === STATUS.error ? 'bg-red-100 dark:bg-red-900/30' :
          'bg-slate-100 dark:bg-slate-700'}
      `}>
        {status === STATUS.done && <CheckCircle size={15} className="text-emerald-500" />}
        {status === STATUS.running && <Loader2 size={15} className="text-white animate-spin" />}
        {status === STATUS.error && <XCircle size={15} className="text-red-500" />}
        {status === STATUS.idle && <Icon size={14} className="text-slate-400 dark:text-slate-500" />}
      </div>
      <div className="flex-1 min-w-0">
        <p className={`text-sm font-medium transition-colors duration-200
          ${status === STATUS.done ? 'text-slate-700 dark:text-slate-300' :
            status === STATUS.running ? 'text-indigo-700 dark:text-indigo-300' :
            status === STATUS.error ? 'text-red-600 dark:text-red-400' :
            'text-slate-400 dark:text-slate-600'}
        `}>
          {step.label}
        </p>
        {message && status !== STATUS.idle && (
          <p className={`text-xs mt-0.5 truncate
            ${status === STATUS.error ? 'text-red-500' : 'text-slate-400 dark:text-slate-500'}
          `}>{message}</p>
        )}
      </div>
      {status === STATUS.done && (
        <Badge variant="green" className="text-[10px] flex-shrink-0">
          <CheckCircle size={10} className="mr-1" />OK
        </Badge>
      )}
      {status === STATUS.error && (
        <Badge variant="red" className="text-[10px] flex-shrink-0">Erreur</Badge>
      )}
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
        <p className="text-xs text-slate-400 dark:text-slate-500 mt-2">Taille max. 20 Mo</p>
      </div>
      {fileErr && (
        <p className="mt-2 text-xs text-red-500 flex items-center gap-1">
          <AlertTriangle size={12} /> {fileErr}
        </p>
      )}
    </div>
  )
}

// ─── Missing fields form ──────────────────────────────────
function MissingFieldsForm({ fields, formData, onChange }) {
  if (!fields || fields.length === 0) return null

  return (
    <div className="flex flex-col gap-3">
      {fields.map((field) => (
        <div key={field.name} className="flex flex-col gap-1">
          <label className="text-xs font-medium text-slate-600 dark:text-slate-400 flex items-center gap-1">
            {field.label}
            {field.required && <span className="text-red-500">*</span>}
          </label>

          {field.type === 'textarea' ? (
            <textarea
              className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-600
                bg-white dark:bg-slate-800 text-sm text-slate-800 dark:text-slate-200
                focus:outline-none focus:ring-2 focus:ring-indigo-300 dark:focus:ring-indigo-600
                resize-none transition-all"
              rows={3}
              placeholder={field.placeholder || ''}
              value={formData[field.name] || ''}
              onChange={(e) => onChange(field.name, e.target.value)}
            />
          ) : field.type === 'select' ? (
            <select
              className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-600
                bg-white dark:bg-slate-800 text-sm text-slate-800 dark:text-slate-200
                focus:outline-none focus:ring-2 focus:ring-indigo-300 dark:focus:ring-indigo-600
                transition-all appearance-none"
              value={formData[field.name] || ''}
              onChange={(e) => onChange(field.name, e.target.value)}
            >
              <option value="">Sélectionner...</option>
              {(field.options || []).map((opt) => (
                <option key={opt} value={opt}>{opt}</option>
              ))}
            </select>
          ) : field.type === 'members_list' ? (
            <MembersField
              fieldDef={field}
              value={formData[field.name] || []}
              onChange={(v) => onChange(field.name, v)}
            />
          ) : (
            <input
              type="text"
              className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-600
                bg-white dark:bg-slate-800 text-sm text-slate-800 dark:text-slate-200
                focus:outline-none focus:ring-2 focus:ring-indigo-300 dark:focus:ring-indigo-600
                transition-all"
              placeholder={field.placeholder || ''}
              value={formData[field.name] || ''}
              onChange={(e) => onChange(field.name, e.target.value)}
            />
          )}
        </div>
      ))}
    </div>
  )
}

function MembersField({ fieldDef, value, onChange }) {
  const members = Array.isArray(value) ? value : []

  const addMember = () => {
    const empty = {}
    ;(fieldDef.fields || []).forEach((f) => { empty[f.name] = '' })
    onChange([...members, empty])
  }

  const removeMember = (i) => {
    onChange(members.filter((_, idx) => idx !== i))
  }

  const updateMember = (i, key, val) => {
    const updated = members.map((m, idx) => idx === i ? { ...m, [key]: val } : m)
    onChange(updated)
  }

  return (
    <div className="flex flex-col gap-2">
      {members.map((member, i) => (
        <div key={i} className="flex gap-2 items-start p-3 rounded-xl bg-slate-50 dark:bg-slate-700/40 border border-slate-100 dark:border-slate-600">
          <div className="flex-1 grid grid-cols-1 gap-1.5">
            {(fieldDef.fields || []).map((f) => (
              <input
                key={f.name}
                type="text"
                placeholder={f.label}
                className="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-600
                  bg-white dark:bg-slate-800 text-xs text-slate-800 dark:text-slate-200
                  focus:outline-none focus:ring-2 focus:ring-indigo-300 dark:focus:ring-indigo-600"
                value={member[f.name] || ''}
                onChange={(e) => updateMember(i, f.name, e.target.value)}
              />
            ))}
          </div>
          <button
            onClick={() => removeMember(i)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors flex-shrink-0"
          >
            <Trash2 size={14} />
          </button>
        </div>
      ))}
      <button
        onClick={addMember}
        className="flex items-center gap-1.5 text-xs text-indigo-500 hover:text-indigo-700 font-medium py-1 transition-colors"
      >
        <Plus size={13} /> Ajouter un membre
      </button>
    </div>
  )
}

// ─── Main page ────────────────────────────────────────────
export function AutoWorkflow() {
  const toast = useToast()
  const {
    state: wfState,
    setUpload, setSections, setSectionsContent,
    setImprovedSections, setMissingFields, setFormData,
    updateFormField, setGeneratedFilename,
  } = useWorkflow()

  const [file, setFile] = useState(null)
  const [running, setRunning] = useState(false)
  const [globalStatus, setGlobalStatus] = useState('idle')
  const [stepStatuses, setStepStatuses] = useState(
    () => Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle]))
  )
  const [stepMessages, setStepMessages] = useState({})
  const [pipeline, setPipeline] = useState({})
  const [blobData, setBlobData] = useState(null)
  const [filename, setFilename] = useState('')
  const [globalError, setGlobalError] = useState('')
  const [docs, setDocs] = useLocalStorage('smartformat-docs', [])

  // Missing fields inline form
  const [showMissingForm, setShowMissingForm] = useState(false)
  const [localFormData, setLocalFormData] = useState({})
  const [missingFields, setMissingFieldsLocal] = useState([])

  const setStep = (id, status, message = '') => {
    setStepStatuses(prev => ({ ...prev, [id]: status }))
    if (message) setStepMessages(prev => ({ ...prev, [id]: message }))
  }

  const updateField = (key, value) => {
    setLocalFormData(prev => ({ ...prev, [key]: value }))
    updateFormField(key, value)
  }

  const runPipeline = useCallback(async (selectedFile) => {
    setRunning(true)
    setGlobalStatus('running')
    setGlobalError('')
    setBlobData(null)
    setShowMissingForm(false)
    setStepStatuses(Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle])))
    setStepMessages({})

    const data = {}

    try {
      // ── ÉTAPE 1 : Upload + analyse structurelle non-destructive ──
      setStep('upload', STATUS.running, 'Analyse structurelle en cours...')
      const processResult = await processDocument(selectedFile)

      data.documentType = processResult.document_type
      data.text = processResult.raw_text || processResult.preview || ''
      data.textLength = processResult.text_length
      data.sectionsContent = processResult.sections_content || {}
      data.extractedMeta = processResult.extracted_meta || {}
      data.missingFromProcess = processResult.missing_fields || []
      data.sectionsCount = processResult.sections_count || 0

      setStep('upload', STATUS.done,
        `${DOC_TYPE_NAMES[data.documentType] || data.documentType} • ${data.sectionsCount} section(s) détectée(s)`
      )
      setUpload({
        file: selectedFile,
        text: data.text,
        documentType: data.documentType,
        textLength: data.textLength,
        preview: processResult.preview,
      })
      setSections(Object.keys(data.sectionsContent))
      setSectionsContent(data.sectionsContent)

      // ── ÉTAPE 2 : Normalisation académique (correction légère, non-destructive) ──
      setStep('improve', STATUS.running, 'Correction académique légère...')

      let improved = data.sectionsContent
      try {
        // Améliorer uniquement les sections non vides (corps du document)
        const bodyKeys = Object.entries(data.sectionsContent)
          .filter(([, v]) => v && v.trim() && v.length > 30)
          .reduce((acc, [k, v]) => ({ ...acc, [k]: v }), {})

        if (Object.keys(bodyKeys).length > 0) {
          const improveResult = await improveSections(bodyKeys)
          improved = {
            ...data.sectionsContent,
            ...(improveResult.improved_sections || {}),
          }
        }
      } catch {
        // Fallback : garder l'original (non-destructif)
        improved = data.sectionsContent
      }

      data.improved = improved
      setImprovedSections(improved)
      setStep('improve', STATUS.done, 'Contenu normalisé')

      // ── ÉTAPE 3 : Informations manquantes ───────────────────────
      setStep('params', STATUS.running, 'Vérification des informations...')

      const missing = data.missingFromProcess
      const found = Object.fromEntries(
        Object.entries(data.extractedMeta).filter(([, v]) => v !== null && v !== undefined && v !== '')
      )

      data.coverData = found
      setLocalFormData(found)
      setFormData(found)
      setMissingFields({ found: data.extractedMeta, missing_fields: missing })
      setMissingFieldsLocal(missing)

      const missingRequired = missing.filter(f => f.required)

      if (missingRequired.length > 0) {
        setStep('params', STATUS.done,
          `${Object.keys(found).length} trouvé(s) • ${missingRequired.length} requis manquant(s)`
        )
        // Afficher le formulaire inline
        setShowMissingForm(true)
        setRunning(false)
        setGlobalStatus('needs_params')
        setPipeline(data)
        return
      }

      setStep('params', STATUS.done,
        `${Object.keys(found).length} information(s) complète(s)`
      )

      // ── ÉTAPE 4 : Génération DOCX ────────────────────────────────
      await runGenerate(data)

    } catch (err) {
      const failedStep = STEPS.find(s => stepStatuses[s.id] === STATUS.running)
      if (failedStep) setStep(failedStep.id, STATUS.error, err.message)
      setGlobalError(err.message)
      setGlobalStatus('error')
      toast(err.message, 'error')
    } finally {
      setRunning(false)
    }
  }, [])

  const runGenerate = async (data) => {
    setStep('generate', STATUS.running, 'Export DOCX en cours...')

    const meta = {
      ...data.coverData,
      ...localFormData,
      ...wfState.formData,
    }

    const safeFilename = (meta.titre || meta.theme || data.documentType || 'document')
      .replace(/[^a-zA-Z0-9_\- ]/g, '').trim().replace(/ /g, '_').slice(0, 60) || 'document'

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
    setGlobalStatus('done')

    setDocs(prev => [{
      filename: fname,
      documentType: data.documentType,
      date: new Date().toISOString(),
      sectionsCount: Object.keys(data.sectionsContent).length,
    }, ...prev.slice(0, 19)])

    toast('Document généré avec succès !', 'success')
  }

  const handleContinueFromParams = async () => {
    setRunning(true)
    setGlobalStatus('running')
    setShowMissingForm(false)
    try {
      await runGenerate(pipeline)
    } catch (err) {
      setStep('generate', STATUS.error, err.message)
      setGlobalError(err.message)
      setGlobalStatus('error')
      toast(err.message, 'error')
    } finally {
      setRunning(false)
    }
  }

  const handleFile = (f) => {
    setFile(f)
    setGlobalStatus('idle')
    setGlobalError('')
    setBlobData(null)
    setShowMissingForm(false)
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
    setShowMissingForm(false)
    setStepStatuses(Object.fromEntries(STEPS.map(s => [s.id, STATUS.idle])))
    setStepMessages({})
    setPipeline({})
    setLocalFormData({})
    setMissingFieldsLocal([])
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
              Uploadez votre document — SmartFormat le refactorise sans détruire votre contenu
            </p>
          </div>
          {(globalStatus === 'done' || globalStatus === 'error' || globalStatus === 'needs_params') && (
            <Button variant="ghost" size="sm" onClick={handleReset} leftIcon={<RotateCcw size={15} />}>
              Nouveau document
            </Button>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6 flex-1">

          {/* ── Left panel ─────────────────────────────── */}
          <div className="lg:col-span-2 flex flex-col gap-4">

            {/* Drop zone */}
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

            {/* File info during processing */}
            {(running || globalStatus === 'done' || globalStatus === 'error' || globalStatus === 'needs_params') && file && (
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
                  Pipeline SmartFormat
                </span>
                {running && (
                  <span className="text-xs text-indigo-500 font-medium animate-pulse">
                    {doneCount}/{totalSteps}
                  </span>
                )}
                {globalStatus === 'done' && (
                  <span className="text-xs text-emerald-500 font-medium flex items-center gap-1">
                    <CheckCircle size={12} /> Complété
                  </span>
                )}
                {globalStatus === 'needs_params' && (
                  <span className="text-xs text-amber-500 font-medium flex items-center gap-1">
                    <AlertTriangle size={12} /> Infos requises
                  </span>
                )}
              </div>

              {/* Progress bar */}
              {(running || globalStatus === 'done' || globalStatus === 'needs_params') && (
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
                  />
                ))}
              </div>
            </div>

            {/* CTA buttons */}
            <div className="flex flex-col gap-2">
              {globalStatus === 'idle' && (
                <Button
                  variant="primary" size="xl"
                  onClick={() => file && runPipeline(file)}
                  disabled={!file}
                  leftIcon={<Sparkles size={20} />}
                  className="w-full justify-center"
                >
                  Formater avec SmartFormat
                </Button>
              )}

              {globalStatus === 'needs_params' && (
                <Button
                  variant="primary" size="lg"
                  onClick={handleContinueFromParams}
                  leftIcon={<ChevronRight size={18} />}
                  className="w-full justify-center"
                >
                  Valider et générer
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
                    Télécharger le document (.docx)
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
          </div>

          {/* ── Right panel ────────────────────────────── */}
          <div className="lg:col-span-3 flex flex-col gap-4">

            {/* Idle state — informations */}
            {globalStatus === 'idle' && !file && (
              <div className="card p-6 flex flex-col gap-5 h-full">
                <div>
                  <h3 className="font-display font-600 text-slate-900 dark:text-white mb-1">
                    Comment ça marche ?
                  </h3>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    SmartFormat analyse la structure réelle de votre document et le refactorise selon la charte académique, sans détruire votre contenu.
                  </p>
                </div>
                <div className="flex flex-col gap-3">
                  {[
                    { Icon: Upload, title: 'Importez votre document', desc: 'PDF, DOCX, TXT — le moteur lit tous les objets Word (paragraphes, tableaux, images)' },
                    { Icon: Search, title: 'Analyse structurelle', desc: 'Détection multi-signaux des titres : style, gras, majuscules, taille police, alignement' },
                    { Icon: Settings, title: 'Complétion intelligente', desc: 'Les métadonnées existantes sont extraites. Seuls les champs réellement manquants sont demandés' },
                    { Icon: FileCheck, title: 'Document normalisé', desc: 'Export DOCX conforme à la charte académique, avec TOC, pagination et mise en forme' },
                  ].map(({ Icon, title, desc }, i) => (
                    <div key={i} className="flex items-start gap-3">
                      <div className="w-8 h-8 rounded-xl bg-indigo-50 dark:bg-indigo-900/30 flex items-center justify-center flex-shrink-0 mt-0.5">
                        <Icon size={15} className="text-indigo-500" />
                      </div>
                      <div>
                        <p className="text-sm font-medium text-slate-800 dark:text-slate-200">{title}</p>
                        <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">{desc}</p>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="pt-3 border-t border-slate-100 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-xs text-slate-400 dark:text-slate-500">
                    <div className="w-2 h-2 rounded-full bg-emerald-400" />
                    <span>Principe fondamental : <strong className="text-slate-600 dark:text-slate-300">préserver d'abord, corriger ensuite</strong></span>
                  </div>
                </div>
              </div>
            )}

            {/* File selected, not running yet */}
            {globalStatus === 'idle' && file && (
              <div className="card p-6 flex flex-col gap-4 h-full">
                <div className="flex items-center gap-2">
                  <FileText size={18} className="text-indigo-500" />
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">
                    Document sélectionné
                  </h3>
                </div>
                <div className="px-4 py-4 rounded-2xl bg-slate-50 dark:bg-slate-700/30 border border-slate-100 dark:border-slate-600">
                  <p className="font-medium text-slate-800 dark:text-slate-200 mb-1">{file.name}</p>
                  <p className="text-xs text-slate-400 dark:text-slate-500">{formatSize(file.size)}</p>
                </div>
                <p className="text-sm text-slate-500 dark:text-slate-400 leading-relaxed">
                  Cliquez sur <strong>Formater avec SmartFormat</strong> pour lancer l'analyse structurelle complète.
                  Le système préservera intégralement votre contenu.
                </p>
              </div>
            )}

            {/* Running — analysis preview */}
            {running && (
              <div className="card p-6 flex flex-col gap-4 h-full">
                <div className="flex items-center gap-2">
                  <Loader2 size={16} className="text-indigo-500 animate-spin" />
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">
                    Analyse en cours...
                  </h3>
                </div>
                <div className="flex flex-col gap-3">
                  {STEPS.map((step, i) => {
                    const s = stepStatuses[step.id]
                    return (
                      <div key={step.id} className={`flex items-center gap-3 text-sm transition-all duration-300
                        ${s === STATUS.idle ? 'opacity-30' : ''}`}>
                        {s === STATUS.done && <CheckCircle size={16} className="text-emerald-500 flex-shrink-0" />}
                        {s === STATUS.running && <Loader2 size={16} className="text-indigo-500 animate-spin flex-shrink-0" />}
                        {s === STATUS.error && <XCircle size={16} className="text-red-500 flex-shrink-0" />}
                        {s === STATUS.idle && <div className="w-4 h-4 rounded-full border border-slate-300 dark:border-slate-600 flex-shrink-0 flex items-center justify-center">
                          <span className="text-[9px] text-slate-400">{i + 1}</span>
                        </div>}
                        <span className={`${s === STATUS.running ? 'text-indigo-700 dark:text-indigo-300 font-medium' : 'text-slate-600 dark:text-slate-400'}`}>
                          {step.label}
                        </span>
                        {stepMessages[step.id] && s === STATUS.done && (
                          <span className="text-xs text-slate-400 ml-auto truncate max-w-[200px]">
                            {stepMessages[step.id]}
                          </span>
                        )}
                      </div>
                    )
                  })}
                </div>

                {pipeline.documentType && (
                  <div className="mt-2 px-4 py-3 rounded-xl bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-100 dark:border-indigo-700/30">
                    <p className="text-xs font-medium text-indigo-700 dark:text-indigo-300">
                      Type détecté : {DOC_TYPE_NAMES[pipeline.documentType] || pipeline.documentType}
                    </p>
                    {pipeline.sectionsCount > 0 && (
                      <p className="text-xs text-indigo-500 mt-0.5">
                        {pipeline.sectionsCount} section(s) identifiée(s)
                      </p>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Missing fields form */}
            {globalStatus === 'needs_params' && showMissingForm && (
              <div className="card p-6 flex flex-col gap-4">
                <div className="flex items-center gap-2">
                  <AlertTriangle size={16} className="text-amber-500" />
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">
                    Informations manquantes
                  </h3>
                  <Badge variant="amber" className="text-[10px] ml-auto">
                    {missingFields.filter(f => f.required).length} requis
                  </Badge>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Ces informations n'ont pas été trouvées dans votre document. Veuillez les compléter pour finaliser la page de garde.
                </p>
                <MissingFieldsForm
                  fields={missingFields}
                  formData={localFormData}
                  onChange={updateField}
                />
              </div>
            )}

            {/* Done state */}
            {globalStatus === 'done' && (
              <div className="card p-6 flex flex-col gap-4">
                <div className="flex items-center gap-2">
                  <CheckCircle size={18} className="text-emerald-500" />
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">
                    Document généré avec succès
                  </h3>
                </div>
                <div className="px-4 py-4 rounded-2xl bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-100 dark:border-emerald-700/30">
                  <p className="text-sm font-medium text-emerald-800 dark:text-emerald-200 mb-1">
                    {filename}
                  </p>
                  <p className="text-xs text-emerald-600 dark:text-emerald-400">
                    {DOC_TYPE_NAMES[pipeline.documentType] || pipeline.documentType} • Normalisé selon la charte académique
                  </p>
                </div>

                {pipeline.sectionsContent && (
                  <div>
                    <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-2">
                      Sections générées
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {Object.entries(pipeline.sectionsContent)
                        .filter(([, v]) => v && String(v).trim())
                        .map(([key]) => (
                          <span key={key} className="px-2 py-0.5 rounded-lg bg-slate-100 dark:bg-slate-700 text-xs text-slate-600 dark:text-slate-400">
                            {key.replace(/_/g, ' ')}
                          </span>
                        ))
                      }
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
