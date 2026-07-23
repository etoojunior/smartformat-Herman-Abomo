import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { CheckCircle, Clock, Layers } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { ProgressBar } from '../components/ui/ProgressBar'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { useWorkflow } from '../context/WorkflowContext'
import { useToast } from '../components/ui/Toast'
import { getDisplaySectionEntries, getSectionDisplayLabel, getSectionSnippet, getVisualStats } from '../utils/documentData'

const STEPS = [
  { label: 'Type validé côté utilisateur', dur: 600 },
  { label: 'Découpage intelligent des sections', dur: 700 },
  { label: 'Analyse et validation de la structure', dur: 600 },
  { label: 'Préparation de l’aperçu', dur: 300 },
  { label: 'Application de la charte académique', dur: 500 },
  { label: 'Préparation de la configuration', dur: 400 },
]

const DOC_LABELS = { memoire: 'Mémoire', rapport_stage: 'Rapport de stage', rapport_projet: 'Rapport de projet', expose: 'Exposé', demande: 'Demande' }
export function Analyze() {
  const navigate = useNavigate()
  const toast = useToast()
  const { state: { documentType, sectionsContent, detectedSections, sectionDetails, visualManifest }, setImprovedSections, setStep } = useWorkflow()
  const [done, setDone] = useState(0)
  const [elapsed, setElapsed] = useState(0)
  const [error, setError] = useState(null)
  const ran = useRef(false)
  const displaySectionEntries = getDisplaySectionEntries(sectionsContent, detectedSections, sectionDetails, { documentType, visualManifest })
  const sections = displaySectionEntries.map(([key]) => key)
  const visualStats = getVisualStats(visualManifest, sectionsContent)

  useEffect(() => {
    if (!sections.length) { navigate('/upload'); return }
    if (ran.current) return
    ran.current = true
    runPipeline()
  }, [])

  useEffect(() => {
    const t = setInterval(() => setElapsed(e => e + 1), 1000)
    return () => clearInterval(t)
  }, [])

  const delay = ms => new Promise(r => setTimeout(r, ms))

  const runPipeline = async () => {
    try {
      await delay(STEPS[0].dur); setDone(1)
      await delay(STEPS[1].dur); setDone(2)
      await delay(STEPS[2].dur); setDone(3)

      // Ne jamais appeler l'IA pendant l'analyse : l'analyse doit rester rapide
      // et l'aperçu doit refléter uniquement les sections détectées par le backend.
      setImprovedSections({ sections: { ...sectionsContent }, aiApplied: false })
      setDone(4)
      await delay(STEPS[4].dur); setDone(5)
      await delay(STEPS[5].dur); setDone(6)
      setStep(2)
      await delay(500)
      navigate('/missing')
    } catch (err) {
      setError(err.message)
      toast(err.message, 'error')
    }
  }

  const fmtTime = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
  const progress = Math.round((done / STEPS.length) * 100)
  const estTotal = STEPS.reduce((a, s) => a + s.dur, 0) / 1000
  const remaining = Math.max(0, Math.round(estTotal - elapsed))

  return (
    <PageContainer maxWidth="max-w-6xl">
      <PageHeader eyebrow="Analyse" title="Analyse du document" subtitle="Les sections viennent du backend : le frontend affiche aussi les pages techniques détectées, même si leur contenu est généré au rendu." />
      <WorkflowStepper currentStep={1} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-5">
        <div className="flex flex-col gap-4 lg:col-span-2">
          <div className="card p-5">
            <div className="mb-4 flex items-center justify-between gap-3">
              <h3 className="font-black text-slate-900 dark:text-white">Étapes du traitement</h3>
              <Badge variant="blue">{progress}%</Badge>
            </div>
            <div className="flex flex-col gap-3">
              {STEPS.map((step, i) => {
                const isDone = i < done
                const isActive = i === done && !error
                return (
                  <div key={step.label} className="flex items-center gap-3 rounded-2xl bg-slate-50/70 p-3 dark:bg-white/5">
                    <div className={`grid h-7 w-7 shrink-0 place-items-center rounded-full ${isDone ? 'bg-blue-600 text-white' : isActive ? 'bg-blue-50 text-blue-600 ring-4 ring-blue-100 dark:bg-blue-400/10 dark:text-blue-200 dark:ring-blue-400/10' : 'bg-slate-100 text-slate-400 dark:bg-slate-800 dark:text-slate-500'}`}>
                      {isDone ? <CheckCircle size={14} /> : isActive ? <div className="h-2 w-2 animate-pulse rounded-full bg-blue-600 dark:bg-blue-300" /> : <span className="text-[10px] font-black">{i + 1}</span>}
                    </div>
                    <span className={`text-sm font-bold leading-snug ${isDone ? 'text-slate-700 dark:text-slate-200' : isActive ? 'text-blue-700 dark:text-blue-200' : 'text-slate-400 dark:text-slate-500'}`}>{step.label}</span>
                  </div>
                )
              })}
            </div>
            <div className="mt-5"><ProgressBar value={progress} label="Progression globale" animated={done < STEPS.length} /></div>
            <div className="mt-4 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
              <div className="flex items-center gap-1"><Clock size={12} /><span className="font-mono font-bold">{fmtTime(elapsed)}</span></div>
              <div className="flex items-center gap-1"><Layers size={12} /><span className="font-mono font-bold">{done}/{STEPS.length}</span></div>
            </div>
          </div>

          {error && (
            <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-400/20 dark:bg-red-400/10 dark:text-red-200">
              {error}
              <Button variant="outline" size="sm" onClick={() => navigate('/upload')} className="mt-3">Retour</Button>
            </div>
          )}
        </div>

        <div className="lg:col-span-3">
          <div className="card h-full p-5">
            <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <h3 className="font-black text-slate-900 dark:text-white">Aperçu basé sur les sections détectées</h3>
              {documentType && <Badge variant="indigo">{DOC_LABELS[documentType] || documentType}</Badge>}
            </div>
            <div className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm dark:border-blue-400/10 dark:bg-slate-950/60">
              <div className="border-b border-slate-100 px-6 py-5 text-center dark:border-white/5">
                <div className="text-xs font-black uppercase tracking-widest text-slate-600 dark:text-slate-300">Document utilisateur</div>
                <div className="mt-1 text-xs font-bold text-slate-400 dark:text-slate-500">Aperçu structurel non fictif</div>
              </div>
              <div className="relative min-h-[280px] space-y-3 overflow-hidden px-5 py-4">
                {displaySectionEntries.slice(0, 12).map(([sec, value, detail], i) => (
                  <div key={sec} className="animate-fade-up rounded-2xl border border-slate-100 bg-slate-50/70 p-3 dark:border-white/5 dark:bg-white/5" style={{ animationDelay: `${i * 60}ms` }}>
                    <div className="mb-1 flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className={`truncate text-xs font-black uppercase tracking-wide ${i < done * 1.4 ? 'text-blue-600 dark:text-blue-300' : 'text-slate-400 dark:text-slate-500'}`}>{getSectionDisplayLabel(sec, detail)}</div>
                        <p className="mt-1 line-clamp-2 text-[11px] leading-5 text-slate-500 dark:text-slate-400">{detail?.generated ? detail.preview : getSectionSnippet(value, 135)}</p>
                      </div>
                      <div className="flex shrink-0 flex-col items-end gap-1">
                        <span className={`rounded-full px-2 py-0.5 text-[9px] font-black ${detail?.generated ? 'bg-indigo-50 text-indigo-600 dark:bg-indigo-400/10 dark:text-indigo-200' : 'bg-emerald-50 text-emerald-600 dark:bg-emerald-400/10 dark:text-emerald-200'}`}>{detail?.generated ? 'Générée' : 'Détectée'}</span>
                        {detail?.role && <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[9px] text-slate-500 dark:bg-white/10 dark:text-slate-400">{detail.role}</span>}
                      </div>
                    </div>
                  </div>
                ))}
                {done < STEPS.length && <div className="pointer-events-none absolute left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-blue-400 to-transparent shadow-[0_0_8px_rgba(59,130,246,0.6)] transition-all duration-700" style={{ top: `${(done / STEPS.length) * 100}%` }} />}
              </div>
              <div className="grid grid-cols-2 gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3 text-[10px] text-slate-500 dark:border-white/5 dark:bg-white/5 dark:text-slate-400 sm:grid-cols-5">
                <span>Temps : {fmtTime(remaining)}</span>
                <span className="font-mono">{sections.length} sections</span>
                <span className="font-mono">{visualStats.figures} figures</span>
                <span className="font-mono">{visualStats.tables} tableaux</span>
                <span className="font-mono">{visualStats.excelObjects} Excel/OLE</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  )
}
