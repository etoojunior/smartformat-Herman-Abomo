import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, Search, Scissors, AlertTriangle, RefreshCw , CheckCircle} from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { SectionsList } from '../components/workflow/SectionsList'
import { Button } from '../components/ui/Button'
import { Spinner } from '../components/ui/Spinner'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'
import { detectSections, splitSections } from '../services/api'
import { useToast } from '../components/ui/Toast'
import { Select } from '../components/ui/FormFields'

const DOC_TYPES = [
  { value: 'memoire', label: 'Mémoire' },
  { value: 'rapport_stage', label: 'Rapport de stage' },
  { value: 'rapport_projet', label: 'Rapport de projet' },
  { value: 'expose', label: 'Exposé académique' },
  { value: 'demande', label: 'Demande administrative' },
]

export function Analyze() {
  const navigate = useNavigate()
  const toast = useToast()
  const {
    state: { extractedText, documentType, preview },
    setSections,
    setSectionsContent,
    setDocumentType,
    setStep,
  } = useWorkflow()

  const [detectLoading, setDetectLoading] = useState(false)
  const [splitLoading, setSplitLoading] = useState(false)
  const [sections, setSectionsLocal] = useState([])
  const [sectionsContent, setSectionsContentLocal] = useState({})
  const [phase, setPhase] = useState('idle') // idle | detected | split
  const [error, setError] = useState(null)
  const [localDocType, setLocalDocType] = useState(documentType || '')

  // Auto-detect on mount if we have text
  useEffect(() => {
    if (extractedText && sections.length === 0) {
      handleDetect()
    }
  }, [])

  const handleDetect = async () => {
    if (!extractedText) {
      toast("Aucun texte à analyser. Veuillez d'abord uploader un document.", 'warning')
      navigate('/upload')
      return
    }

    setDetectLoading(true)
    setError(null)

    try {
      const data = await detectSections(extractedText)
      const detected = data.sections || []
      setSectionsLocal(detected)
      setPhase('detected')

      if (localDocType) {
        setDocumentType(localDocType)
      }

      toast(`${detected.length} section(s) détectée(s)`, 'success')
    } catch (err) {
      setError(err.message)
      toast(err.message, 'error')
    } finally {
      setDetectLoading(false)
    }
  }

  const handleSplit = async () => {
    if (!sections.length) {
      toast('Aucune section à découper', 'warning')
      return
    }

    setSplitLoading(true)
    setError(null)

    try {
      const data = await splitSections(extractedText, sections)
      const content = data.sections_content || {}
      setSectionsContentLocal(content)
      setPhase('split')

      // Save to context
      setSections(sections)
      setSectionsContent(content)

      toast(`Document découpé en ${Object.keys(content).length} section(s)`, 'success')
    } catch (err) {
      setError(err.message)
      toast(err.message, 'error')
    } finally {
      setSplitLoading(false)
    }
  }

  const handleContinue = () => {
    if (phase !== 'split') {
      toast('Veuillez d\'abord découper les sections', 'warning')
      return
    }
    setStep(2)
    navigate('/improve')
  }

  const noText = !extractedText

  return (
    <PageContainer>
      <WorkflowStepper currentStep={1} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main panel */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          {/* Document type override */}
          <div className="card p-5">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-indigo-100 dark:bg-indigo-900/30 flex items-center justify-center">
                  <Search size={18} className="text-indigo-500" />
                </div>
                <div>
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">
                    Détection des sections
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    L'IA analyse la structure de votre document
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Select
                  options={DOC_TYPES.map(d => d.label)}
                  value={DOC_TYPES.find(d => d.value === localDocType)?.label || ''}
                  onChange={(e) => {
                    const found = DOC_TYPES.find(d => d.label === e.target.value)
                    if (found) { setLocalDocType(found.value); setDocumentType(found.value) }
                  }}
                  className="w-48"
                />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleDetect}
                  loading={detectLoading}
                  disabled={noText}
                  leftIcon={<RefreshCw size={14} />}
                >
                  {sections.length > 0 ? 'Relancer' : 'Analyser'}
                </Button>
              </div>
            </div>
          </div>

          {/* Sections result */}
          <div className="card p-5">
            {detectLoading ? (
              <div className="flex flex-col items-center gap-4 py-12">
                <div className="relative">
                  <Spinner size="lg" />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <Sparkles size={16} className="text-indigo-400 animate-pulse" />
                  </div>
                </div>
                <div className="text-center">
                  <p className="font-medium text-slate-700 dark:text-slate-300 text-sm">
                    Analyse IA en cours...
                  </p>
                  <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">
                    LLaMA 3.3 analyse la structure du document
                  </p>
                </div>
              </div>
            ) : sections.length > 0 ? (
              <div>
                <div className="flex items-center justify-between mb-4">
                  <h4 className="font-medium text-slate-800 dark:text-slate-200 text-sm">
                    Sections identifiées
                  </h4>
                  <Badge variant="indigo">{sections.length} sections</Badge>
                </div>
                <SectionsList
                  sections={sections}
                  sectionsContent={sectionsContent}
                />
              </div>
            ) : (
              <div className="flex flex-col items-center gap-3 py-10 text-center">
                <div className="w-12 h-12 rounded-xl bg-slate-100 dark:bg-slate-700 flex items-center justify-center">
                  <Search size={20} className="text-slate-400" />
                </div>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  {noText
                    ? 'Aucun document uploadé'
                    : 'Cliquez sur "Analyser" pour détecter les sections'
                  }
                </p>
                {noText && (
                  <Button variant="outline" size="sm" onClick={() => navigate('/upload')}>
                    Uploader un document
                  </Button>
                )}
              </div>
            )}
          </div>

          {/* Error */}
          {error && (
            <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-700/50 text-red-600 dark:text-red-400 text-sm">
              <AlertTriangle size={16} className="flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
        </div>

        {/* Right panel */}
        <div className="flex flex-col gap-4">
          {/* Preview */}
          {preview && (
            <div className="card p-5">
              <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-3">
                Aperçu du texte
              </h4>
              <div className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed font-mono bg-slate-50 dark:bg-slate-700/30 rounded-lg p-3 max-h-32 overflow-y-auto">
                {preview}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="card p-5">
            <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-4">
              Étapes suivantes
            </h4>
            <div className="flex flex-col gap-3">
              <Button
                variant="outline"
                size="md"
                onClick={handleSplit}
                loading={splitLoading}
                disabled={sections.length === 0 || phase === 'split'}
                leftIcon={<Scissors size={16} />}
                className="w-full justify-center"
              >
                {phase === 'split' ? <><CheckCircle size={14} className='mr-1.5 inline' />Sections découpées</> : 'Découper les sections'}
              </Button>

              <Button
                variant="primary"
                size="md"
                onClick={handleContinue}
                disabled={phase !== 'split'}
                leftIcon={<Sparkles size={16} />}
                className="w-full justify-center"
              >
                Amélioration IA →
              </Button>
            </div>

            {phase === 'split' && (
              <div className="mt-3 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-900/20 text-xs text-emerald-700 dark:text-emerald-300">
                {Object.keys(sectionsContent).length} section(s) prêtes pour l'amélioration
              </div>
            )}
          </div>
        </div>
      </div>
    </PageContainer>
  )
}
