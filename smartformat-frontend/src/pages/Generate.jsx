import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, AlertTriangle, Download, CheckCircle , Circle, Play} from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { DocumentPreview } from '../components/workflow/DocumentPreview'
import { Button } from '../components/ui/Button'
import { ProgressBar } from '../components/ui/ProgressBar'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'
import { generateDocument, downloadBlob } from '../services/api'
import { useToast } from '../components/ui/Toast'
import { useLocalStorage } from '../hooks/useLocalStorage'

/** Aligné sur AutoWorkflow : meta = extrait filtré + formulaire + header_style */
function buildGenerateMeta(foundData, formData, documentType) {
  const filtered = Object.fromEntries(
    Object.entries(foundData || {}).filter(
      ([, v]) => v !== null && v !== undefined && v !== ''
    )
  )
  return {
    ...filtered,
    ...(formData || {}),
    header_style: documentType === 'memoire' ? 'memoire' : 'standard',
  }
}

const GENERATION_PHASES = [
  { label: 'Initialisation', progress: 5, duration: 800 },
  { label: 'Préparation du contenu', progress: 15, duration: 1200 },
  { label: 'Construction page de garde', progress: 25, duration: 1500 },
  { label: 'Table des matières', progress: 35, duration: 1000 },
  { label: 'Traitement des sections', progress: 55, duration: 2000 },
  { label: 'Mise en forme académique', progress: 70, duration: 1500 },
  { label: 'Insertion tableaux & figures', progress: 80, duration: 1200 },
  { label: 'Numérotation des pages', progress: 88, duration: 800 },
  { label: 'Finalisation DOCX', progress: 95, duration: 1000 },
  { label: 'Téléchargement prêt', progress: 100, duration: 400 },
]

export function Generate() {
  const navigate = useNavigate()
  const toast = useToast()
  const {
    state: { documentType, improvedSections, sectionsContent, formData, foundData, detectedSections },
    setGeneratedFilename, setStep,
  } = useWorkflow()

  const [phase, setPhase] = useState('idle')
  const [progress, setProgress] = useState(0)
  const [phaseLabel, setPhaseLabel] = useState('')
  const [error, setError] = useState(null)
  const [blobData, setBlobData] = useState(null)
  const [filename, setFilename] = useState('')
  const [docs, setDocs] = useLocalStorage('smartformat-docs', [])

  const sections = detectedSections.length > 0 ? detectedSections : Object.keys(sectionsContent)
  const content = Object.keys(improvedSections).length > 0 ? improvedSections : sectionsContent
  const meta = buildGenerateMeta(foundData, formData, documentType)

  // Animate phases
  const animatePhases = async () => {
    for (const p of GENERATION_PHASES) {
      setPhaseLabel(p.label)
      setProgress(p.progress)
      await new Promise(r => setTimeout(r, p.duration))
    }
  }

  const handleGenerate = async () => {
    setPhase('generating')
    setError(null)

    // Start visual animation in parallel
    animatePhases()

    try {
      const meta = buildGenerateMeta(foundData, formData, documentType)
      const safeFilename = (meta.titre || meta.theme || documentType || 'document')
        .replace(/[^a-zA-Z0-9_\- ]/g, '').trim().replace(/ /g, '_').slice(0, 60) || 'document'
      const response = await generateDocument({
        document_type: documentType,
        meta,
        sections_content: content,
        filename: safeFilename,
      })

      // Extract filename from headers
      const disposition = response.headers?.['content-disposition'] || ''
      const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/)
      const fname = match ? match[1].replace(/['"]/g, '') : `SmartFormat_${documentType}_${Date.now()}.docx`

      setBlobData(response.data)
      setFilename(fname)
      setGeneratedFilename(fname)
      setPhase('done')
      setProgress(100)
      setPhaseLabel('Document généré avec succès !')

      // Save to history
      setDocs(prev => [{
        filename: fname,
        documentType,
        date: new Date().toISOString(),
        sectionsCount: sections.length,
      }, ...prev.slice(0, 19)])

      toast('Document généré avec succès !', 'success')

      // Auto navigate to result
      setTimeout(() => {
        setStep(6)
        navigate('/result')
      }, 2000)
    } catch (err) {
      setPhase('error')
      setError(err.message)
      toast(err.message, 'error')
    }
  }

  const handleDownload = () => {
    if (blobData && filename) {
      downloadBlob(blobData, filename)
    }
  }

  const isGenerating = phase === 'generating'
  const isDone = phase === 'done'

  return (
    <PageContainer maxWidth="max-w-6xl">
      <WorkflowStepper currentStep={5} />

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Left control panel */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          <div className="card p-5">
            <div className="flex items-center gap-3 mb-4">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-300
                ${isDone ? 'bg-emerald-100 dark:bg-emerald-900/30' : 'step-active shadow-glow'}`}>
                {isDone
                  ? <CheckCircle size={18} className="text-emerald-500" />
                  : <Sparkles size={18} className="text-white" />
                }
              </div>
              <div>
                <h3 className="font-display font-600 text-slate-900 dark:text-white">
                  {isDone ? 'Document prêt !' : 'Génération DOCX'}
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  {isDone ? filename : 'Export académique professionnel'}
                </p>
              </div>
            </div>

            {/* Progress */}
            {(isGenerating || isDone) && (
              <div className="mb-4">
                <ProgressBar
                  value={progress}
                  animated={isGenerating}
                  label={phaseLabel}
                  color={isDone ? 'green' : 'indigo'}
                />
              </div>
            )}

            {/* Phase log */}
            {isGenerating && (
              <div className="bg-slate-900 dark:bg-slate-950 rounded-xl p-4 font-mono text-xs overflow-hidden mb-4">
                <div className="flex items-center gap-2 mb-2">
                  <div className="flex gap-1">
                    <div className="w-2.5 h-2.5 rounded-full bg-red-500" />
                    <div className="w-2.5 h-2.5 rounded-full bg-amber-500" />
                    <div className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                  </div>
                  <span className="text-slate-500 text-[10px]">smartformat — generation</span>
                </div>
                <div className="space-y-1">
                  {GENERATION_PHASES.slice(0, Math.ceil(progress / 10) + 1).map((p, i) => (
                    <div key={i} className={`flex items-center gap-2 text-[11px] transition-all duration-300
                      ${p.progress <= progress ? 'text-emerald-400' : 'text-slate-600'}`}>
                      <span>{p.progress <= progress ? <CheckCircle size={11} className='text-emerald-400 inline' /> : <Circle size={11} className='text-slate-600 inline' />}</span>
                      <span>{p.label}</span>
                    </div>
                  ))}
                  {isGenerating && (
                    <div className="flex items-center gap-1.5 text-indigo-400 text-[11px]">
                      <Play size={11} className="text-indigo-400 animate-pulse inline" />
                      <span className="typing-cursor">{phaseLabel}</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Action buttons */}
            <div className="flex flex-col gap-2">
              {phase === 'idle' && (
                <Button
                  variant="primary" size="lg"
                  onClick={handleGenerate}
                  leftIcon={<Sparkles size={18} />}
                  className="w-full justify-center"
                >
                  Générer le document
                </Button>
              )}

              {isDone && (
                <>
                  <Button
                    variant="success" size="lg"
                    onClick={handleDownload}
                    leftIcon={<Download size={18} />}
                    className="w-full justify-center"
                  >
                    Télécharger le DOCX
                  </Button>
                  <Button
                    variant="secondary" size="md"
                    onClick={() => { setStep(6); navigate('/result') }}
                    className="w-full justify-center"
                  >
                    Voir les détails →
                  </Button>
                </>
              )}
            </div>

            {error && (
              <div className="mt-3 flex items-start gap-2 px-4 py-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-700/50 text-red-600 dark:text-red-400 text-xs">
                <AlertTriangle size={14} className="flex-shrink-0 mt-0.5" />
                <div>
                  <p className="font-medium">Erreur de génération</p>
                  <p className="mt-0.5 opacity-80">{error}</p>
                  <button onClick={handleGenerate} className="mt-2 underline font-medium">Réessayer</button>
                </div>
              </div>
            )}
          </div>

          {/* Doc info */}
          <div className="card p-5">
            <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-3">Récapitulatif</h4>
            <div className="flex flex-col gap-2.5">
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500 dark:text-slate-400">Type</span>
                <Badge variant="indigo" className="text-[10px]">
                  {documentType?.replace('_', ' ')}
                </Badge>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500 dark:text-slate-400">Sections</span>
                <span className="font-medium text-slate-700 dark:text-slate-300">{sections.length}</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500 dark:text-slate-400">Champs remplis</span>
                <span className="font-medium text-slate-700 dark:text-slate-300">
                  {Object.keys(formData).filter(k => formData[k]).length}
                </span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500 dark:text-slate-400">Format</span>
                <Badge variant="green" className="text-[10px]">DOCX</Badge>
              </div>
            </div>
          </div>
        </div>

        {/* Right preview panel */}
        <div className="lg:col-span-3">
          <div className="card p-5 h-full flex flex-col">
            <div className="flex items-center gap-2 mb-4">
              <Sparkles size={15} className="text-indigo-500" />
              <span className="font-medium text-slate-700 dark:text-slate-300 text-sm">
                Aperçu IA en temps réel
              </span>
              {isGenerating && (
                <div className="flex gap-0.5 ml-auto">
                  {[0, 1, 2].map(i => (
                    <div key={i} className="w-1 h-1 rounded-full bg-indigo-400 animate-bounce"
                      style={{ animationDelay: `${i * 150}ms` }} />
                  ))}
                </div>
              )}
            </div>
            <div className="flex-1">
              <DocumentPreview
                documentType={documentType}
                meta={meta}
                sections={sections}
                sectionsContent={content}
                isGenerating={isGenerating}
                progress={progress}
                phase={phase}
              />
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  )
}
