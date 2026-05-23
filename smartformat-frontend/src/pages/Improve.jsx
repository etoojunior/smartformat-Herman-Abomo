import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, ChevronDown, ChevronUp, AlertTriangle, Eye, EyeOff , CheckCircle} from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Spinner } from '../components/ui/Spinner'
import { ProgressBar } from '../components/ui/ProgressBar'
import { useWorkflow } from '../context/WorkflowContext'
import { improveSections } from '../services/api'
import { useToast } from '../components/ui/Toast'

const SECTION_LABELS = {
  page_garde: 'Page de garde', dedicace: 'Dédicace', remerciements: 'Remerciements',
  resume: 'Résumé', abstract: 'Abstract', table_matieres: 'Table des matières',
  introduction: 'Introduction', introduction_generale: 'Introduction générale',
  revue_litterature: 'Revue de littérature', materiel_methodes: 'Matériel et méthodes',
  resultats_discussion: 'Résultats et discussion', presentation_entreprise: "Présentation de l'entreprise",
  analyse_besoins: 'Analyse des besoins', conception: 'Conception', realisation: 'Réalisation',
  tests_resultats: 'Tests et résultats', conclusion: 'Conclusion',
  conclusion_generale: 'Conclusion générale', references_bibliographiques: 'Références bibliographiques',
  annexes: 'Annexes',
}

function SectionCard({ sectionKey, original, improved, index }) {
  const [expanded, setExpanded] = useState(false)
  const [showOriginal, setShowOriginal] = useState(false)
  const label = SECTION_LABELS[sectionKey] || sectionKey
  const hasImproved = !!improved
  const diff = improved && original ? improved.length - original.length : 0

  return (
    <div
      className="card overflow-hidden animate-fade-up"
      style={{ animationDelay: `${index * 60}ms` }}
    >
      <div
        className="flex items-center gap-3 px-5 py-4 cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-700/30 transition-colors"
        onClick={() => setExpanded(e => !e)}
      >
        <div className={`w-2 h-2 rounded-full flex-shrink-0 ${hasImproved ? 'bg-emerald-400' : 'bg-slate-300 dark:bg-slate-600 animate-pulse'}`} />
        <span className="font-medium text-slate-800 dark:text-slate-200 text-sm flex-1">{label}</span>
        <div className="flex items-center gap-2 flex-shrink-0">
          {hasImproved ? (
            <>
              <Badge variant="green" className="text-[10px]">Amélioré</Badge>
              {diff !== 0 && (
                <Badge variant={diff > 0 ? 'indigo' : 'amber'} className="text-[10px] font-mono">
                  {diff > 0 ? '+' : ''}{diff} car.
                </Badge>
              )}
            </>
          ) : (
            <Badge variant="default" className="text-[10px]">En attente</Badge>
          )}
          {expanded ? <ChevronUp size={14} className="text-slate-400" /> : <ChevronDown size={14} className="text-slate-400" />}
        </div>
      </div>

      {expanded && (
        <div className="border-t border-slate-100 dark:border-slate-700 px-5 py-4 animate-fade-in">
          {hasImproved && (
            <div className="flex items-center gap-2 mb-3">
              <button
                onClick={() => setShowOriginal(false)}
                className={`text-xs px-3 py-1 rounded-lg font-medium transition-all ${!showOriginal ? 'bg-indigo-100 dark:bg-indigo-900/40 text-indigo-700 dark:text-indigo-300' : 'text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700'}`}
              >
                <span className="flex items-center gap-1"><Sparkles size={11} /> Amélioré</span>
              </button>
              <button
                onClick={() => setShowOriginal(true)}
                className={`text-xs px-3 py-1 rounded-lg font-medium transition-all ${showOriginal ? 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300' : 'text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700'}`}
              >
                Original
              </button>
            </div>
          )}
          <div className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed font-mono bg-slate-50 dark:bg-slate-700/30 rounded-xl p-4 max-h-48 overflow-y-auto whitespace-pre-wrap">
            {showOriginal ? (original || '—') : (improved || original || '—')}
          </div>
        </div>
      )}
    </div>
  )
}

export function Improve() {
  const navigate = useNavigate()
  const toast = useToast()
  const {
    state: { sectionsContent, detectedSections },
    setImprovedSections, setStep,
  } = useWorkflow()

  const [loading, setLoading] = useState(false)
  const [improved, setImproved] = useState({})
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)
  const [done, setDone] = useState(false)

  const sections = detectedSections.length > 0 ? detectedSections : Object.keys(sectionsContent)

  const handleImprove = async () => {
    if (!Object.keys(sectionsContent).length) {
      toast('Aucune section à améliorer', 'warning')
      return
    }
    setLoading(true)
    setError(null)
    setProgress(0)

    // Simulate incremental progress while waiting
    const progressInterval = setInterval(() => {
      setProgress(p => Math.min(p + 2, 90))
    }, 400)

    try {
      const data = await improveSections(sectionsContent)
      clearInterval(progressInterval)
      setProgress(100)

      const result = data.improved_sections || data
      setImproved(result)
      setImprovedSections(result)
      setDone(true)
      toast(`${Object.keys(result).length} section(s) améliorées`, 'success')
    } catch (err) {
      clearInterval(progressInterval)
      setError(err.message)
      toast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleContinue = () => {
    setStep(3)
    navigate('/missing')
  }

  const improvedCount = Object.keys(improved).length

  return (
    <PageContainer>
      <WorkflowStepper currentStep={2} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 flex flex-col gap-4">
          {/* Header card */}
          <div className="card p-5">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl step-active flex items-center justify-center shadow-glow">
                  <Sparkles size={18} className="text-white" />
                </div>
                <div>
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">Amélioration IA</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Réécriture académique et correction par LLaMA 3.3
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant="indigo">{sections.length} sections</Badge>
                {improvedCount > 0 && <Badge variant="green">{improvedCount} améliorées</Badge>}
              </div>
            </div>
            {loading && (
              <div className="mt-4">
                <ProgressBar value={progress} animated label="Amélioration en cours..." />
              </div>
            )}
          </div>

          {/* Sections list */}
          {loading && improvedCount === 0 ? (
            <div className="card p-12 flex flex-col items-center gap-4">
              <div className="relative">
                <Spinner size="xl" />
                <div className="absolute inset-0 flex items-center justify-center">
                  <Sparkles size={20} className="text-indigo-400 animate-pulse" />
                </div>
              </div>
              <div className="text-center">
                <p className="font-display font-600 text-slate-700 dark:text-slate-300">Amélioration IA en cours</p>
                <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Le modèle réécrit chaque section académiquement...</p>
              </div>
            </div>
          ) : sections.length > 0 ? (
            <div className="flex flex-col gap-3">
              {sections.map((section, i) => (
                <SectionCard
                  key={section}
                  sectionKey={section}
                  original={sectionsContent[section]}
                  improved={improved[section]}
                  index={i}
                />
              ))}
            </div>
          ) : (
            <div className="card p-10 text-center">
              <p className="text-slate-500 dark:text-slate-400 text-sm">Aucune section disponible. Retournez à l'étape d'analyse.</p>
              <Button variant="outline" size="sm" onClick={() => navigate('/analyze')} className="mt-3 mx-auto">
                Retour à l'analyse
              </Button>
            </div>
          )}

          {error && (
            <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-700/50 text-red-600 dark:text-red-400 text-sm">
              <AlertTriangle size={16} className="flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
        </div>

        {/* Right panel */}
        <div className="flex flex-col gap-4">
          <div className="card p-5">
            <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-4">Actions</h4>
            <div className="flex flex-col gap-3">
              <Button
                variant="primary"
                size="md"
                onClick={handleImprove}
                loading={loading}
                disabled={done || !Object.keys(sectionsContent).length}
                leftIcon={<Sparkles size={16} />}
                className="w-full justify-center"
              >
                {done ? <><CheckCircle size={15} className='mr-1.5 inline' />Amélioré</> : 'Lancer l\'amélioration'}
              </Button>
              <Button
                variant="secondary"
                size="md"
                onClick={handleContinue}
                disabled={!done}
                className="w-full justify-center"
              >
                Continuer →
              </Button>
            </div>
            {done && (
              <div className="mt-3 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-900/20 text-xs text-emerald-700 dark:text-emerald-300">
                Toutes les sections ont été améliorées. Prêt pour l'étape suivante.
              </div>
            )}
          </div>

          <div className="card p-5 bg-indigo-50/50 dark:bg-indigo-900/10 border-indigo-100 dark:border-indigo-800/30">
            <h4 className="font-medium text-indigo-700 dark:text-indigo-300 text-sm mb-2 flex items-center gap-1.5">
              <Sparkles size={14} /> Ce que fait l'IA
            </h4>
            <ul className="flex flex-col gap-1.5">
              {['Améliore le style académique', 'Corrige la grammaire et l\'orthographe', 'Enrichit le vocabulaire', 'Restructure les paragraphes', 'Respecte la norme académique'].map(item => (
                <li key={item} className="text-xs text-indigo-600/80 dark:text-indigo-400/80 flex items-center gap-1.5">
                  <span className="w-1 h-1 rounded-full bg-indigo-400 flex-shrink-0" />
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </PageContainer>
  )
}
