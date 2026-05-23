import { useEffect, useState, useRef } from 'react'
import { Sparkles, FileText, List, BookOpen, AlignLeft, Table2, ChevronRight, Search, CheckCircle } from 'lucide-react'
import { ProgressBar } from '../ui/ProgressBar'

// Section labels mapping
const SECTION_LABELS = {
  page_garde: 'Page de garde',
  dedicace: 'Dédicace',
  remerciements: 'Remerciements',
  resume: 'Résumé',
  abstract: 'Abstract',
  table_matieres: 'Table des matières',
  liste_figures: 'Liste des figures',
  liste_tableaux: 'Liste des tableaux',
  liste_abreviations: 'Liste des abréviations',
  sommaire: 'Sommaire',
  introduction: 'Introduction',
  introduction_generale: 'Introduction générale',
  revue_litterature: 'Revue de littérature',
  materiel_methodes: 'Matériel et méthodes',
  resultats_discussion: 'Résultats et discussion',
  presentation_entreprise: "Présentation de l'entreprise",
  difficultes_rencontrees: 'Difficultés rencontrées',
  analyse_besoins: 'Analyse des besoins',
  conception: 'Conception',
  realisation: 'Réalisation',
  tests_resultats: 'Tests et résultats',
  conclusion: 'Conclusion',
  conclusion_generale: 'Conclusion générale',
  references_bibliographiques: 'Références bibliographiques',
  annexes: 'Annexes',
}

const AI_STATUS_MESSAGES = [
  { Icon: Search,      text: 'Analyse de la structure du document...' },
  { Icon: FileText,    text: 'Génération de la page de garde...' },
  { Icon: List,        text: 'Construction de la table des matières...' },
  { Icon: Sparkles,    text: "Application de l'IA sur les sections..." },
  { Icon: AlignLeft,   text: 'Mise en forme académique...' },
  { Icon: Table2,      text: 'Insertion des tableaux et figures...' },
  { Icon: BookOpen,    text: 'Numérotation des pages...' },
  { Icon: CheckCircle, text: 'Finalisation du document...' },
]

function TextLine({ text, delay = 0, width = '100%' }) {
  const [visible, setVisible] = useState(false)
  const [typed, setTyped] = useState('')

  useEffect(() => {
    const t1 = setTimeout(() => {
      setVisible(true)
      if (text) {
        let i = 0
        const interval = setInterval(() => {
          setTyped(text.slice(0, i + 1))
          i++
          if (i >= text.length) clearInterval(interval)
        }, 18)
        return () => clearInterval(interval)
      }
    }, delay)
    return () => clearTimeout(t1)
  }, [delay, text])

  if (!visible) return null

  return (
    <div
      className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-600 animate-reveal overflow-hidden"
      style={{ width, animationDelay: `${delay}ms` }}
    >
      {text && (
        <div className="h-full w-full relative">
          <div
            className="h-full bg-slate-300 dark:bg-slate-500 rounded-full transition-all duration-100"
            style={{ width: `${(typed.length / text.length) * 100}%` }}
          />
        </div>
      )}
    </div>
  )
}

function CoverPage({ meta, documentType, visible }) {
  if (!visible) return null

  const typeName = {
    memoire: 'MÉMOIRE',
    rapport_stage: 'RAPPORT DE STAGE',
    rapport_projet: 'RAPPORT DE PROJET',
    expose: 'EXPOSÉ ACADÉMIQUE',
    demande: 'DEMANDE ADMINISTRATIVE',
  }[documentType] || 'DOCUMENT ACADÉMIQUE'

  return (
    <div className="animate-doc-build">
      {/* University header */}
      <div className="text-center mb-4 animate-reveal" style={{ animationDelay: '100ms' }}>
        <div className="w-8 h-8 mx-auto rounded-full bg-indigo-100 dark:bg-indigo-900/40 flex items-center justify-center mb-1.5">
          <BookOpen size={14} className="text-indigo-500" />
        </div>
        <div className="h-2 w-28 mx-auto rounded-full bg-slate-200 dark:bg-slate-600 mb-1" />
        <div className="h-1.5 w-20 mx-auto rounded-full bg-slate-100 dark:bg-slate-700" />
      </div>

      {/* Divider */}
      <div
        className="h-px bg-gradient-to-r from-transparent via-indigo-300 dark:via-indigo-600 to-transparent mb-4 animate-reveal"
        style={{ animationDelay: '300ms' }}
      />

      {/* Type badge */}
      <div
        className="text-center mb-3 animate-reveal"
        style={{ animationDelay: '500ms' }}
      >
        <span className="text-[9px] font-display font-700 tracking-widest text-indigo-600 dark:text-indigo-400 uppercase">
          {typeName}
        </span>
      </div>

      {/* Title block */}
      <div className="space-y-1.5 mb-4">
        {[80, 65, 45].map((w, i) => (
          <TextLine key={i} delay={600 + i * 200} width={`${w}%`} />
        ))}
      </div>

      {/* Thin divider */}
      <div
        className="h-px bg-slate-100 dark:bg-slate-700 mb-4 animate-reveal"
        style={{ animationDelay: '1200ms' }}
      />

      {/* Author info */}
      <div
        className="flex flex-col gap-1.5 animate-reveal"
        style={{ animationDelay: '1400ms' }}
      >
        {meta?.etudiant && (
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-indigo-100 dark:bg-indigo-900/30 flex-shrink-0" />
            <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-600 flex-grow" style={{ maxWidth: '60%' }} />
          </div>
        )}
        {meta?.encadreur && (
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-slate-100 dark:bg-slate-700 flex-shrink-0" />
            <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-700 flex-grow" style={{ maxWidth: '50%' }} />
          </div>
        )}
      </div>

      {/* Year */}
      <div
        className="text-center mt-4 animate-reveal"
        style={{ animationDelay: '1800ms' }}
      >
        <div className="h-2 w-20 mx-auto rounded-full bg-slate-200 dark:bg-slate-600" />
      </div>
    </div>
  )
}

function TableOfContents({ sections, visible }) {
  const [revealed, setRevealed] = useState(0)

  useEffect(() => {
    if (!visible) return
    let count = 0
    const interval = setInterval(() => {
      count++
      setRevealed(count)
      if (count >= sections.length) clearInterval(interval)
    }, 200)
    return () => clearInterval(interval)
  }, [visible, sections])

  if (!visible) return null

  return (
    <div className="animate-doc-build">
      <div className="flex items-center gap-1.5 mb-3 pb-1.5 border-b border-slate-200 dark:border-slate-700">
        <List size={11} className="text-indigo-500" />
        <span className="text-[9px] font-display font-700 tracking-wider text-slate-700 dark:text-slate-300 uppercase">
          Table des matières
        </span>
      </div>
      <div className="space-y-1.5">
        {sections.slice(0, revealed).map((section, i) => {
          const label = SECTION_LABELS[section] || section
          const isChapter = !['page_garde', 'dedicace', 'remerciements', 'resume', 'abstract',
            'table_matieres', 'liste_figures', 'liste_tableaux', 'liste_abreviations',
            'sommaire', 'references_bibliographiques', 'annexes'].includes(section)
          return (
            <div
              key={section}
              className="flex items-center justify-between animate-reveal gap-2"
              style={{ animationDelay: `${i * 80}ms` }}
            >
              <div className="flex items-center gap-1.5">
                {isChapter && (
                  <ChevronRight size={8} className="text-indigo-300 flex-shrink-0" />
                )}
                <div
                  className={`h-1.5 rounded-full ${isChapter ? 'bg-slate-200 dark:bg-slate-600' : 'bg-slate-100 dark:bg-slate-700'}`}
                  style={{ width: `${40 + Math.random() * 60}px` }}
                />
              </div>
              <div className="flex items-center gap-1">
                <div className="h-px w-8 border-b border-dotted border-slate-200 dark:border-slate-700" />
                <div className="h-1.5 w-4 rounded-full bg-slate-200 dark:bg-slate-600" />
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function SectionBlock({ sectionKey, content, index, visible, delay = 0 }) {
  const [charVisible, setCharVisible] = useState(0)
  const label = SECTION_LABELS[sectionKey] || sectionKey
  const lines = Math.min(8, Math.ceil((content?.length || 200) / 80))

  useEffect(() => {
    if (!visible) return
    const t = setTimeout(() => {
      let c = 0
      const step = Math.ceil(lines / 8)
      const interval = setInterval(() => {
        c += step
        setCharVisible(c)
        if (c >= lines) clearInterval(interval)
      }, 120)
      return () => clearInterval(interval)
    }, delay)
    return () => clearTimeout(t)
  }, [visible, delay, lines])

  if (!visible) return null

  const isChapter = index > 2
  const chapterNum = isChapter ? index - 2 : null

  return (
    <div className="animate-doc-build" style={{ animationDelay: `${delay}ms` }}>
      {/* Section title */}
      <div className="flex items-center gap-2 mb-2">
        {isChapter && (
          <span className="text-[8px] font-display font-700 text-indigo-500 bg-indigo-100 dark:bg-indigo-900/30 px-1.5 py-0.5 rounded">
            {chapterNum}
          </span>
        )}
        <div
          className={`h-2.5 rounded-full ${isChapter ? 'bg-indigo-200 dark:bg-indigo-700/50' : 'bg-slate-200 dark:bg-slate-600'}`}
          style={{ width: `${label.length * 4 + 30}px`, maxWidth: '70%' }}
        />
      </div>

      {/* Content lines */}
      <div className="space-y-1.5 pl-2">
        {Array.from({ length: Math.min(lines, charVisible) }).map((_, i) => {
          const isLastLine = i === lines - 1
          const w = isLastLine ? `${30 + Math.random() * 40}%` : `${85 + Math.random() * 15}%`
          return (
            <div
              key={i}
              className="h-1.5 rounded-full bg-slate-100 dark:bg-slate-700 animate-reveal"
              style={{ width: w, animationDelay: `${i * 60}ms` }}
            />
          )
        })}

        {/* Occasional "table" block */}
        {lines > 5 && charVisible >= lines && (
          <div className="mt-2 border border-slate-100 dark:border-slate-700 rounded overflow-hidden animate-reveal">
            <div className="flex">
              {[30, 40, 30].map((w, i) => (
                <div
                  key={i}
                  className={`flex-shrink-0 h-4 border-r last:border-r-0 border-slate-100 dark:border-slate-700 flex items-center px-1`}
                  style={{ width: `${w}%` }}
                >
                  <div className={`h-1 rounded-full w-full ${i === 0 ? 'bg-indigo-100 dark:bg-indigo-900/30' : 'bg-slate-100 dark:bg-slate-700'}`} />
                </div>
              ))}
            </div>
            {[1, 2].map((row) => (
              <div key={row} className="flex border-t border-slate-100 dark:border-slate-700">
                {[30, 40, 30].map((w, i) => (
                  <div key={i} className="flex-shrink-0 h-3 border-r last:border-r-0 border-slate-100 dark:border-slate-700 flex items-center px-1" style={{ width: `${w}%` }}>
                    <div className="h-1 rounded-full bg-slate-100 dark:bg-slate-700" style={{ width: `${50 + Math.random() * 40}%` }} />
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export function DocumentPreview({
  documentType,
  meta = {},
  sections = [],
  sectionsContent = {},
  isGenerating = false,
  progress = 0,
  phase = 'idle', // idle | analyzing | building | formatting | done
}) {
  const [buildStep, setBuildStep] = useState(0)
  const [statusIndex, setStatusIndex] = useState(0)
  const scrollRef = useRef(null)

  useEffect(() => {
    if (!isGenerating) return

    const interval = setInterval(() => {
      setStatusIndex((i) => (i + 1) % AI_STATUS_MESSAGES.length)
    }, 1800)

    return () => clearInterval(interval)
  }, [isGenerating])

  useEffect(() => {
    if (!isGenerating) return
    let step = 0
    const totalSections = Math.max(sections.length, 3)
    const stepDelay = Math.max(600, (30000 / totalSections))

    const advance = () => {
      step++
      setBuildStep(step)
      if (step < totalSections + 3) {
        setTimeout(advance, stepDelay)
      }
    }
    setTimeout(advance, 1000)
  }, [isGenerating, sections.length])

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [buildStep])

  const docSections = sections.length > 0 ? sections : [
    'page_garde', 'table_matieres', 'introduction', 'conclusion'
  ]

  const statusMsg = AI_STATUS_MESSAGES[statusIndex]

  return (
    <div className="flex flex-col h-full">
      {/* AI status bar */}
      {(isGenerating || phase === 'done') && (
        <div className={`px-4 py-3 rounded-xl mb-3 flex items-center gap-3 transition-all duration-500
          ${phase === 'done'
            ? 'bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-200 dark:border-emerald-700/50'
            : 'bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-700/50'
          }
        `}>
          <span className="text-base animate-float">{phase === 'done' ? <CheckCircle size={15} className='text-emerald-500' /> : <statusMsg.Icon size={14} className='text-indigo-500' />}</span>
          <div className="flex-1">
            <p className="text-xs font-medium text-indigo-700 dark:text-indigo-300">
              {phase === 'done' ? 'Document généré avec succès !' : statusMsg.text}
            </p>
            {isGenerating && progress > 0 && (
              <div className="mt-1.5">
                <ProgressBar value={progress} animated showPercent={false} />
              </div>
            )}
          </div>
          {isGenerating && (
            <div className="flex gap-0.5">
              {[0, 1, 2].map((i) => (
                <div
                  key={i}
                  className="w-1 h-1 rounded-full bg-indigo-400 animate-bounce"
                  style={{ animationDelay: `${i * 150}ms` }}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Document paper */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto rounded-xl doc-paper p-6 min-h-[480px] relative"
        style={{ fontFamily: "'DM Sans', sans-serif" }}
      >
        {/* Watermark */}
        <div className="absolute top-4 right-4 opacity-[0.06] pointer-events-none select-none">
          <Sparkles size={64} className="text-indigo-500" />
        </div>

        {/* Page number indicator */}
        <div className="absolute bottom-3 left-1/2 -translate-x-1/2 text-[8px] text-slate-300 dark:text-slate-700 font-mono">
          {buildStep > 0 ? Math.ceil(buildStep / 2) : '—'}
        </div>

        {phase === 'idle' && !isGenerating && (
          <div className="flex flex-col items-center justify-center h-full gap-4 py-12">
            <div className="w-16 h-16 rounded-2xl bg-indigo-100 dark:bg-indigo-900/30 flex items-center justify-center animate-float">
              <FileText size={28} className="text-indigo-400" />
            </div>
            <div className="text-center">
              <p className="font-display font-600 text-slate-600 dark:text-slate-300 text-sm">
                Aperçu du document
              </p>
              <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">
                L'aperçu s'affichera lors de la génération
              </p>
            </div>
          </div>
        )}

        {(isGenerating || phase === 'done') && (
          <div className="space-y-5">
            {/* Step 0: Cover page */}
            <CoverPage
              meta={meta}
              documentType={documentType}
              visible={buildStep >= 1}
            />

            {/* Page break visual */}
            {buildStep >= 2 && (
              <div className="my-4 animate-reveal">
                <div className="h-px bg-slate-100 dark:bg-slate-800 relative">
                  <span className="absolute left-1/2 -translate-x-1/2 -translate-y-1/2 text-[8px] text-slate-300 dark:text-slate-700 bg-white dark:bg-slate-800 px-2 font-mono">
                    — page suivante —
                  </span>
                </div>
              </div>
            )}

            {/* Step 1: Table of contents */}
            <TableOfContents
              sections={docSections}
              visible={buildStep >= 2}
            />

            {/* Steps 2+: Sections */}
            {docSections.map((section, i) => {
              const content = sectionsContent[section] || ''
              return (
                <div key={section}>
                  {buildStep >= i + 3 && i > 0 && (
                    <div className="my-3 animate-reveal">
                      <div className="h-px bg-slate-100 dark:bg-slate-800" />
                    </div>
                  )}
                  <SectionBlock
                    sectionKey={section}
                    content={content}
                    index={i}
                    visible={buildStep >= i + 3}
                    delay={100}
                  />
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Section counter */}
      {(isGenerating || phase === 'done') && (
        <div className="flex items-center justify-between mt-2 px-1">
          <span className="text-[11px] text-slate-400 dark:text-slate-500 font-mono">
            {Math.max(0, buildStep - 2)}/{docSections.length} sections
          </span>
          <span className="text-[11px] text-slate-400 dark:text-slate-500 font-mono">
            {documentType?.replace('_', ' ')}
          </span>
        </div>
      )}
    </div>
  )
}
