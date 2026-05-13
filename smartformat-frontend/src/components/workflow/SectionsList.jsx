import { CheckCircle, Circle, FileText, Hash } from 'lucide-react'
import { Badge } from '../ui/Badge'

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

const SECTION_CATEGORIES = {
  pre: { label: 'Pages préliminaires', color: 'purple' },
  intro: { label: 'Introduction', color: 'blue' },
  chapters: { label: 'Chapitres', color: 'indigo' },
  conclusion: { label: 'Conclusion', color: 'green' },
  post: { label: 'Pages finales', color: 'amber' },
}

function getCategoryForSection(section) {
  if (['page_garde', 'dedicace', 'remerciements', 'resume', 'abstract', 'table_matieres', 'liste_figures', 'liste_tableaux', 'liste_abreviations', 'sommaire'].includes(section))
    return 'pre'
  if (section.includes('introduction'))
    return 'intro'
  if (section.includes('conclusion'))
    return 'conclusion'
  if (['references_bibliographiques', 'annexes'].includes(section))
    return 'post'
  return 'chapters'
}

export function SectionsList({ sections = [], sectionsContent = {}, selectable = false, selected = [], onToggle }) {
  const withContent = sections.filter((s) => sectionsContent[s])
  const withoutContent = sections.filter((s) => !sectionsContent[s])

  const renderSection = (section, index) => {
    const label = SECTION_LABELS[section] || section
    const hasContent = !!sectionsContent[section]
    const isSelected = selected.includes(section)
    const cat = getCategoryForSection(section)
    const catInfo = SECTION_CATEGORIES[cat]
    const charCount = sectionsContent[section]?.length || 0

    return (
      <div
        key={section}
        onClick={() => selectable && onToggle?.(section)}
        className={`
          flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200
          ${selectable ? 'cursor-pointer' : ''}
          ${isSelected && selectable
            ? 'bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-700/50'
            : 'hover:bg-slate-50 dark:hover:bg-slate-700/30 border border-transparent'
          }
        `}
        style={{ animationDelay: `${index * 50}ms` }}
      >
        {selectable ? (
          isSelected
            ? <CheckCircle size={16} className="text-indigo-500 flex-shrink-0" />
            : <Circle size={16} className="text-slate-300 dark:text-slate-600 flex-shrink-0" />
        ) : (
          <Hash size={14} className="text-slate-300 dark:text-slate-600 flex-shrink-0" />
        )}

        <FileText size={15} className={hasContent ? 'text-indigo-400' : 'text-slate-300 dark:text-slate-600'} />

        <div className="flex-1 min-w-0">
          <span className={`text-sm font-medium ${hasContent ? 'text-slate-800 dark:text-slate-200' : 'text-slate-400 dark:text-slate-600'}`}>
            {label}
          </span>
          {hasContent && charCount > 0 && (
            <span className="text-xs text-slate-400 dark:text-slate-500 ml-2 font-mono">
              {charCount.toLocaleString()} car.
            </span>
          )}
        </div>

        <Badge variant={catInfo.color} className="hidden sm:inline-flex text-[10px]">
          {catInfo.label}
        </Badge>

        {hasContent ? (
          <Badge variant="green" dot>Détecté</Badge>
        ) : (
          <Badge variant="default" dot>Absent</Badge>
        )}
      </div>
    )
  }

  return (
    <div className="flex flex-col">
      <div className="flex items-center gap-3 mb-3">
        <span className="badge-green">{withContent.length} section{withContent.length > 1 ? 's' : ''} détectée{withContent.length > 1 ? 's' : ''}</span>
        {withoutContent.length > 0 && (
          <span className="badge-amber">{withoutContent.length} absente{withoutContent.length > 1 ? 's' : ''}</span>
        )}
      </div>
      <div className="flex flex-col divide-y divide-slate-100 dark:divide-slate-700/50">
        {sections.map((section, i) => renderSection(section, i))}
      </div>
    </div>
  )
}
