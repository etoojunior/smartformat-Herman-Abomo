import { CheckCircle, Circle, FileText, Hash } from 'lucide-react'
import { Badge } from '../ui/Badge'

const SECTION_LABELS = {
  page_garde: 'Page de garde', dedicace: 'Dédicace', remerciements: 'Remerciements',
  resume: 'Résumé', abstract: 'Abstract', table_matieres: 'Table des matières',
  liste_figures: 'Liste des figures', liste_tableaux: 'Liste des tableaux',
  liste_abreviations: 'Liste des abréviations', sommaire: 'Sommaire',
  introduction: 'Introduction', introduction_generale: 'Introduction générale',
  revue_litterature: 'Revue de littérature', materiel_methodes: 'Matériel et méthodes',
  resultats_discussion: 'Résultats et discussion', presentation_entreprise: "Présentation de l'entreprise",
  difficultes_rencontrees: 'Difficultés rencontrées', analyse_besoins: 'Analyse des besoins',
  conception: 'Conception', realisation: 'Réalisation', tests_resultats: 'Tests et résultats',
  conclusion: 'Conclusion', conclusion_generale: 'Conclusion générale',
  references_bibliographiques: 'Références bibliographiques', annexes: 'Annexes',
}

function getVariant(section) {
  if (['page_garde','dedicace','remerciements','resume','abstract','table_matieres','liste_figures','liste_tableaux','liste_abreviations','sommaire'].includes(section)) return 'purple'
  if (section.includes('introduction')) return 'blue'
  if (section.includes('conclusion')) return 'green'
  if (['references_bibliographiques','annexes'].includes(section)) return 'amber'
  return 'indigo'
}

function getCatLabel(section) {
  if (['page_garde','dedicace','remerciements','resume','abstract','table_matieres','liste_figures','liste_tableaux','liste_abreviations','sommaire'].includes(section)) return 'Préliminaire'
  if (section.includes('introduction')) return 'Introduction'
  if (section.includes('conclusion')) return 'Conclusion'
  if (['references_bibliographiques','annexes'].includes(section)) return 'Annexe'
  return 'Chapitre'
}

export function SectionsList({ sections = [], sectionsContent = {}, selectable = false, selected = [], onToggle }) {
  const withContent = sections.filter(s => sectionsContent[s])
  const withoutContent = sections.filter(s => !sectionsContent[s])

  return (
    <div className="flex flex-col">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <Badge variant="green" dot>{withContent.length} détectée{withContent.length > 1 ? 's' : ''}</Badge>
        {withoutContent.length > 0 && <Badge variant="amber" dot>{withoutContent.length} absente{withoutContent.length > 1 ? 's' : ''}</Badge>}
      </div>
      <div className="divide-y divide-slate-100 dark:divide-white/5">
        {sections.map((section, i) => {
          const label = SECTION_LABELS[section] || section
          const hasContent = !!sectionsContent[section]
          const isSelected = selected.includes(section)
          const charCount = sectionsContent[section]?.length || 0

          return (
            <div
              key={section}
              onClick={() => selectable && onToggle?.(section)}
              className={`flex flex-col gap-2 rounded-2xl px-3 py-3 transition-all duration-200 sm:flex-row sm:items-center ${selectable ? 'cursor-pointer' : ''} ${isSelected && selectable ? 'border border-blue-200 bg-blue-50 dark:border-blue-400/20 dark:bg-blue-400/10' : 'border border-transparent'}`}
              style={{ animationDelay: `${i * 40}ms` }}
            >
              <div className="flex min-w-0 flex-1 items-center gap-3">
                {selectable ? (
                  isSelected ? <CheckCircle size={16} className="shrink-0 text-blue-600 dark:text-blue-300" /> : <Circle size={16} className="shrink-0 text-slate-300 dark:text-slate-600" />
                ) : <Hash size={14} className="shrink-0 text-slate-300 dark:text-slate-600" />}
                <FileText size={15} className={`shrink-0 ${hasContent ? 'text-blue-500 dark:text-blue-300' : 'text-slate-300 dark:text-slate-600'}`} />
                <div className="min-w-0">
                  <span className={`block truncate text-sm font-bold ${hasContent ? 'text-slate-800 dark:text-slate-100' : 'text-slate-400 dark:text-slate-500'}`}>{label}</span>
                  {hasContent && charCount > 0 && <span className="font-mono text-xs text-slate-400 dark:text-slate-500">{charCount.toLocaleString()} car.</span>}
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 pl-7 sm:pl-0">
                <Badge variant={getVariant(section)} className="text-[10px]">{getCatLabel(section)}</Badge>
                {hasContent ? <Badge variant="green" dot className="text-[10px]">Détecté</Badge> : <Badge variant="default" dot className="text-[10px]">Absent</Badge>}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
