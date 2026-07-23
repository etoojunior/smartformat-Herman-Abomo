import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, CheckCircle, Clock, Download, FileText } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { ProgressBar } from '../components/ui/ProgressBar'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { useWorkflow } from '../context/WorkflowContext'
import { generateDocument, downloadBlob } from '../services/api'
import { useToast } from '../components/ui/Toast'
import { useLocalStorage } from '../hooks/useLocalStorage'
import { saveDocumentBlob } from '../services/historyStore'
import { formatDuration, getDisplaySectionEntries, getRealSectionEntries, getSectionDisplayLabel, getVisualStats } from '../utils/documentData'

const GEN_STEPS = [
  { label: 'Structure', detail: 'Création de la structure académique' },
  { label: 'Couverture', detail: 'Génération de la page de garde' },
  { label: 'Tables', detail: 'Table des matières et listes' },
  { label: 'Styles', detail: 'Mise en forme des sections et titres' },
  { label: 'Charte', detail: 'Application de la charte académique' },
  { label: 'Tableaux/Figures', detail: 'Intégration tableaux, figures, images' },
  { label: 'Export', detail: 'Finalisation du document Word' },
]
const DEMANDE_GEN_STEPS = [
  { label: 'En-tête', detail: "Préparation de l'en-tête institutionnel" },
  { label: 'Demandeur', detail: 'Insertion des informations du demandeur' },
  { label: 'Objet', detail: "Mise en forme du destinataire et de l'objet" },
  { label: 'Corps', detail: 'Mise en forme du corps de la demande' },
  { label: 'Signature', detail: 'Formule de politesse et signature' },
  { label: 'Export', detail: 'Finalisation du document Word' },
]
const DOC_LABELS = { memoire: 'Mémoire', rapport_stage: 'Rapport de stage', rapport_projet: 'Rapport de projet', expose: 'Exposé', demande: 'Demande' }
function cleanFilename(raw) { return (raw || 'document').replace(/\.[^.]+$/, '').replace(/[^a-zA-Z0-9_\-\s]/g, '_').trim() || 'document' }
function readDurationHeader(response, fallbackSeconds) {
  const headers = response && response.headers ? response.headers : {}
  const raw = headers['x-generation-duration'] || headers['x-smartformat-processing-time'] || headers['x-processing-time']
  const value = Number(raw)
  return Number.isFinite(value) && value >= 0 ? value : fallbackSeconds
}

export function Generate() {
  const navigate = useNavigate()
  const toast = useToast()
  const [, setDocs] = useLocalStorage('smartformat-docs', [])
  const { state: { documentType, improvedSections, sectionsContent, formData, uploadedFile, filePath, sourceFilePath, documentSessionId, originalFilename, extractedMeta, timings, detectedSections, sectionDetails, visualManifest }, setResult, setStep, setTimings } = useWorkflow()
  const [done, setDone] = useState(0)
  const [elapsed, setElapsed] = useState(0)
  const [error, setError] = useState(null)
  const [blobData, setBlobData] = useState(null)
  const [filename, setFilename] = useState('')
  const ran = useRef(false)
  const visualTimer = useRef(null)
  const activeSteps = documentType === 'demande' ? DEMANDE_GEN_STEPS : GEN_STEPS
  const progress = Math.round((done / activeSteps.length) * 100)
  const remaining = done >= activeSteps.length ? 0 : Math.max(0, activeSteps.length - done)
  const sourceContent = Object.keys(improvedSections || {}).length > 0 ? improvedSections : sectionsContent
  const realContentEntries = useMemo(() => getRealSectionEntries(sourceContent), [sourceContent])
  const content = useMemo(() => Object.fromEntries(realContentEntries), [realContentEntries])
  const displayEntries = useMemo(() => getDisplaySectionEntries(sourceContent, detectedSections, sectionDetails, { documentType, visualManifest }), [sourceContent, detectedSections, sectionDetails, documentType, visualManifest])
  const visualStats = useMemo(() => getVisualStats(visualManifest, sourceContent), [visualManifest, sourceContent])
  const tocEntries = displayEntries
    .slice(0, 10)
    .map(([key, , detail]) => ({ key, label: getSectionDisplayLabel(key, detail) }))

  useEffect(() => { const t = setInterval(() => setElapsed(e => e + 1), 1000); return () => clearInterval(t) }, [])
  useEffect(() => { if (ran.current) return; ran.current = true; runGeneration() }, [])

  const startVisualProgress = () => {
    if (visualTimer.current) clearInterval(visualTimer.current)
    visualTimer.current = setInterval(() => {
      setDone(prev => Math.min(activeSteps.length - 1, prev + 1))
    }, 650)
  }

  const stopVisualProgress = () => {
    if (visualTimer.current) clearInterval(visualTimer.current)
    visualTimer.current = null
  }

  const runGeneration = async () => {
    const generationStartedAt = performance.now()
    startVisualProgress()
    try {
      if (!documentType) {
        throw new Error('Type de document manquant. Retournez à l’importation et choisissez le type.')
      }
      const baseFilename = cleanFilename(originalFilename || (uploadedFile && uploadedFile.name))
      // IA désactivée par défaut dans la génération pour préserver strictement le contenu.
      const cleanMeta = {
        ...(formData || {}),
        options: {
          ...((formData || {}).options || {}),
          enable_ai_correction: false,
          correction_mode: 'light',
          source_file_path: sourceFilePath || filePath || '',
          document_session_id: documentSessionId || '',
        },
      }
      const payload = {
        document_type: documentType,
        sections_content: content || {},
        meta: cleanMeta,
        filename: baseFilename,
        source_file_path: sourceFilePath || filePath || '',
        file_path: filePath || sourceFilePath || '',
        document_session_id: documentSessionId || '',
        visual_manifest: visualManifest || {},
        enable_ai_correction: false,
        correction_mode: 'light',
      }
      const docId = `doc_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
      let blobResponse = null
      let saveOk = false
      let serverId = null
      let apiFilename = `SmartFormat_${documentType || 'document'}_${Date.now()}.docx`

      try {
        blobResponse = await generateDocument(payload)
        const disposition = (blobResponse && blobResponse.headers && blobResponse.headers['content-disposition']) || ''
        const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/)
        apiFilename = (match && match[1]) ? match[1].replace(/['"]/g, '').trim() : `${baseFilename}_SmartFormat.docx`
        const finalBlob = (blobResponse && blobResponse.data) || blobResponse
        setBlobData(finalBlob)
        saveOk = await saveDocumentBlob(docId, finalBlob, apiFilename)
      } catch (apiErr) {
        setError(apiErr.message || 'Erreur de génération')
        toast(apiErr.message || 'Erreur de génération', 'error')
      }

      if (!blobResponse) {
        stopVisualProgress()
        return
      }

      serverId = (blobResponse && blobResponse.headers && blobResponse.headers['x-document-id']) || (blobResponse && blobResponse.headers && blobResponse.headers['x-smartformat-document-id']) || null

      const clientGenerationSeconds = (performance.now() - generationStartedAt) / 1000
      const generationSeconds = readDurationHeader(blobResponse, clientGenerationSeconds)
      const nextTimings = {
        analysisSeconds: (timings && timings.analysisSeconds !== undefined && timings.analysisSeconds !== null ? timings.analysisSeconds : null),
        generationSeconds,
      }
      if (Number.isFinite(Number(nextTimings.analysisSeconds))) {
        nextTimings.totalSeconds = Number(nextTimings.analysisSeconds) + generationSeconds
      }
      setTimings(nextTimings)
      stopVisualProgress()
      setDone(activeSteps.length)
      setFilename(apiFilename)

      const saved = Boolean(blobResponse)
      const resultPayload = {
        filename: apiFilename,
        sectionsCount: Object.keys(content || {}).length,
        visualStats,
        documentType,
        formData: cleanMeta,
        extractedMeta,
        aiCorrectionApplied: false,
        blobData: (blobResponse && blobResponse.data) || blobResponse,
        docId,
        serverId,
        source: serverId ? 'backend' : 'local',
        hasBlob: saved,
        savedInHistory: saveOk,
        timings: nextTimings,
      }
      setResult(resultPayload)
      setDocs(prev => [{ docId, serverId, source: serverId ? 'backend' : 'local', filename: apiFilename, documentType, date: new Date().toISOString(), status: blobResponse ? 'Terminé' : 'Erreur', sectionsCount: Object.keys(content || {}).length, visualStats, hasBlob: saveOk, timings: nextTimings }, ...prev.slice(0, 19)])
      setStep(5)
      window.setTimeout(() => navigate('/result'), 350)
    } catch (err) {
      stopVisualProgress()
      setError(err.message)
      toast(err.message, 'error')
    }
  }
  const handleDownload = () => { if (blobData && filename) downloadBlob(blobData, filename) }

  return (
    <PageContainer maxWidth="max-w-6xl">
      <PageHeader eyebrow="Génération" title="Construction du document" subtitle="Le backend démarre immédiatement. La progression visuelle avance pendant la mise en forme." />
      <WorkflowStepper currentStep={4} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-5">
        <div className="flex flex-col gap-4 lg:col-span-2">
          <div className="card p-5">
            <div className="mb-4 flex items-center justify-between gap-3"><h3 className="font-black text-slate-900 dark:text-white">Étapes</h3><Badge variant="blue">{progress}%</Badge></div>
            <div className="mb-5 space-y-2.5">
              {activeSteps.map((step, i) => {
                const isDone = i < done, isActive = i === done && !error
                return <div key={step.label} className="flex items-start gap-3 rounded-2xl bg-slate-50/70 p-3 dark:bg-white/5"><div className={`mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full ${isDone ? 'bg-blue-600 text-white' : isActive ? 'bg-blue-50 text-blue-600 ring-4 ring-blue-100 dark:bg-blue-400/10 dark:text-blue-200 dark:ring-blue-400/10' : 'bg-slate-100 text-slate-400 dark:bg-slate-800 dark:text-slate-500'}`}>{isDone ? <CheckCircle size={14} /> : isActive ? <div className="h-2 w-2 animate-pulse rounded-full bg-blue-600 dark:bg-blue-300" /> : <span className="text-[10px] font-black">{i + 1}</span>}</div><div><p className={`text-sm font-black ${isDone ? 'text-slate-800 dark:text-slate-100' : isActive ? 'text-blue-700 dark:text-blue-200' : 'text-slate-400 dark:text-slate-500'}`}>{step.label}</p><p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{step.detail}</p></div></div>
              })}
            </div>
            <ProgressBar value={progress} label="Progression" animated={done < activeSteps.length} />
            <div className="mt-4 grid grid-cols-2 gap-3 text-xs"><div className="rounded-2xl bg-slate-50 p-3 dark:bg-white/5"><p className="text-slate-500 dark:text-slate-400">Écoulé</p><p className="mt-1 font-mono font-black text-slate-800 dark:text-slate-100">{formatDuration(elapsed)}</p></div><div className="rounded-2xl bg-slate-50 p-3 text-right dark:bg-white/5"><p className="text-slate-500 dark:text-slate-400">Étapes restantes</p><p className="mt-1 font-mono font-black text-slate-800 dark:text-slate-100">{remaining}</p></div></div>
          </div>
          {error ? <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-400/20 dark:bg-red-400/10 dark:text-red-200"><div className="flex gap-2"><AlertTriangle size={16} className="shrink-0" /><div><p className="font-black">Erreur de génération</p><p className="mt-1 text-xs opacity-80">{error}</p></div></div><Button variant="outline" size="sm" onClick={() => navigate('/configure')} className="mt-3">Retour</Button></div> : done < activeSteps.length ? <div className="rounded-2xl border border-blue-100 bg-blue-50 p-4 text-center text-xs font-bold text-blue-700 dark:border-blue-400/10 dark:bg-blue-400/10 dark:text-blue-200"><Clock size={14} className="mx-auto mb-1" /> Ne fermez pas cette page.</div> : null}
          {done === activeSteps.length && blobData && <Button variant="success" onClick={handleDownload} leftIcon={<Download size={15} />} className="w-full">Télécharger le document</Button>}
        </div>
        <div className="lg:col-span-3"><div className="card h-full p-5"><div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between"><h3 className="font-black text-slate-900 dark:text-white">Aperçu de construction</h3><Badge variant="indigo">{DOC_LABELS[documentType] || 'Document'}</Badge></div><div className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm dark:border-blue-400/10 dark:bg-slate-950/60"><div className="border-b border-slate-100 px-4 py-4 text-center dark:border-white/5"><FileText size={18} className="mx-auto mb-2 text-blue-600 dark:text-blue-300" /><div className="text-[10px] font-black uppercase tracking-widest text-slate-600 dark:text-slate-300">Document SmartFormat</div>{done >= 2 && <div className="mt-2 animate-fade-up"><div className="text-xs font-black text-slate-900 dark:text-white">{formData && formData.theme ? `${formData.theme.slice(0, 70)}${formData.theme.length > 70 ? '...' : ''}` : 'Page de garde'}</div>{formData && formData.etudiant && <div className="mt-1 text-[10px] text-slate-500 dark:text-slate-400">{formData.etudiant}</div>}</div>}</div>{done >= 3 && tocEntries.length > 0 && <div className="border-b border-slate-100 px-4 py-3 dark:border-white/5"><div className="mb-2 text-[10px] font-black uppercase tracking-wider text-slate-400 dark:text-slate-500">Sections préparées</div>{tocEntries.slice(0, Math.min(done, tocEntries.length)).map((item, i) => <div key={item.key} className="flex items-center justify-between gap-3 py-1 text-[11px] animate-fade-up" style={{ animationDelay: `${i * 60}ms` }}><span className="min-w-0 truncate text-slate-600 dark:text-slate-300">{item.label}</span><CheckCircle size={12} className="shrink-0 text-blue-500 dark:text-blue-300" /></div>)}</div>}{done >= 4 && tocEntries[0] && <div className="px-4 py-4 animate-fade-up"><div className="mb-2 text-[10px] font-black uppercase tracking-wide text-blue-600 dark:text-blue-300">{(tocEntries[0] && tocEntries[0].label ? tocEntries[0].label.toUpperCase() : '')}</div><div className="space-y-1.5">{[100, 95, 88, 72, 60].map((w, i) => <div key={i} className="h-1.5 rounded-full bg-slate-100 dark:bg-slate-800" style={{ width: `${w}%` }} />)}</div></div>}<div className="grid grid-cols-2 gap-2 border-t border-slate-100 bg-slate-50 px-4 py-2 text-[10px] text-slate-500 dark:border-white/5 dark:bg-white/5 dark:text-slate-400 sm:grid-cols-5"><span>{tocEntries.length} section(s)</span><span>{visualStats.figures} figures</span><span>{visualStats.tables} tableaux</span><span>{visualStats.images} images</span><span>{DOC_LABELS[documentType] || 'Document'}</span></div></div></div></div>
      </div>
    </PageContainer>
  )
}
