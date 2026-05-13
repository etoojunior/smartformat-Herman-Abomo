import { useNavigate } from 'react-router-dom'
import { CheckCircle, Download, RotateCcw, FileText, Sparkles, Share2, Clock } from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire', rapport_stage: 'Rapport de stage',
  rapport_projet: 'Rapport de projet', expose: 'Exposé académique', demande: 'Demande',
}

const SECTION_LABELS = {
  page_garde: 'Page de garde', dedicace: 'Dédicace', remerciements: 'Remerciements',
  resume: 'Résumé', abstract: 'Abstract', table_matieres: 'Table des matières',
  introduction: 'Introduction', introduction_generale: 'Introduction générale',
  revue_litterature: 'Revue de littérature', materiel_methodes: 'Matériel et méthodes',
  resultats_discussion: 'Résultats et discussion', conception: 'Conception',
  realisation: 'Réalisation', conclusion: 'Conclusion',
  conclusion_generale: 'Conclusion générale', references_bibliographiques: 'Références',
  annexes: 'Annexes',
}

export function Result() {
  const navigate = useNavigate()
  const {
    state: { documentType, generatedFilename, detectedSections, sectionsContent, improvedSections, formData },
    reset,
  } = useWorkflow()

  const sections = detectedSections.length > 0 ? detectedSections : Object.keys(sectionsContent)
  const improved = Object.keys(improvedSections).length > 0 ? improvedSections : sectionsContent
  const totalChars = Object.values(improved).reduce((acc, v) => acc + (v?.length || 0), 0)
  const estimatedPages = Math.ceil(totalChars / 2200)

  const handleNewDocument = () => {
    reset()
    navigate('/upload')
  }

  return (
    <PageContainer>
      <WorkflowStepper currentStep={6} />

      {/* Success hero */}
      <div className="card p-8 mb-6 text-center relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-emerald-50/50 via-white to-indigo-50/30 dark:from-emerald-900/10 dark:via-slate-800 dark:to-indigo-900/10" />
        <div className="relative z-10 flex flex-col items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-emerald-100 dark:bg-emerald-900/40 flex items-center justify-center animate-float">
            <CheckCircle size={32} className="text-emerald-500" />
          </div>
          <div>
            <h2 className="text-2xl font-display font-700 text-slate-900 dark:text-white">
              Document généré avec succès !
            </h2>
            <p className="text-slate-500 dark:text-slate-400 mt-1.5 text-sm">
              Votre {DOC_TYPE_NAMES[documentType] || 'document'} est prêt au téléchargement
            </p>
          </div>
          <div className="flex items-center gap-3 flex-wrap justify-center">
            <Badge variant="green" dot>{generatedFilename || 'Document.docx'}</Badge>
            <Badge variant="indigo">{sections.length} sections</Badge>
            <Badge variant="default">~{estimatedPages} pages</Badge>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Summary */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          {/* Sections generated */}
          <div className="card p-5">
            <h4 className="font-medium text-slate-800 dark:text-slate-200 mb-4 flex items-center gap-2 text-sm">
              <FileText size={15} className="text-indigo-500" />
              Sections générées
            </h4>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {sections.map((section, i) => (
                <div
                  key={section}
                  className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-700/30 animate-fade-up"
                  style={{ animationDelay: `${i * 40}ms` }}
                >
                  <CheckCircle size={12} className="text-emerald-500 flex-shrink-0" />
                  <span className="text-xs text-slate-600 dark:text-slate-400 truncate">
                    {SECTION_LABELS[section] || section}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Cover data summary */}
          {Object.keys(formData).filter(k => formData[k]).length > 0 && (
            <div className="card p-5">
              <h4 className="font-medium text-slate-800 dark:text-slate-200 mb-4 text-sm flex items-center gap-2">
                <Sparkles size={15} className="text-indigo-500" />
                Données de couverture
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {Object.entries(formData)
                  .filter(([, v]) => v && typeof v === 'string')
                  .slice(0, 6)
                  .map(([key, val]) => (
                    <div key={key} className="flex flex-col px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-700/30">
                      <span className="text-[10px] text-slate-400 uppercase tracking-wide">{key}</span>
                      <span className="text-xs font-medium text-slate-700 dark:text-slate-300 mt-0.5 truncate">{val}</span>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Stats */}
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: 'Sections', value: sections.length, icon: FileText, color: 'text-indigo-500', bg: 'bg-indigo-50 dark:bg-indigo-900/20' },
              { label: 'Caractères', value: `${(totalChars / 1000).toFixed(1)}k`, icon: Sparkles, color: 'text-purple-500', bg: 'bg-purple-50 dark:bg-purple-900/20' },
              { label: 'Pages est.', value: `~${estimatedPages}`, icon: Clock, color: 'text-emerald-500', bg: 'bg-emerald-50 dark:bg-emerald-900/20' },
            ].map(({ label, value, icon: Icon, color, bg }) => (
              <div key={label} className="card p-4 text-center">
                <div className={`w-8 h-8 rounded-xl ${bg} flex items-center justify-center mx-auto mb-2`}>
                  <Icon size={15} className={color} />
                </div>
                <p className="text-lg font-display font-700 text-slate-900 dark:text-white">{value}</p>
                <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">{label}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-col gap-4">
          <div className="card p-5">
            <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-4">Actions</h4>
            <div className="flex flex-col gap-3">
              <Button
                variant="primary" size="lg"
                onClick={() => navigate('/generate')}
                leftIcon={<Download size={18} />}
                className="w-full justify-center"
              >
                Télécharger DOCX
              </Button>
              <Button
                variant="secondary" size="md"
                onClick={handleNewDocument}
                leftIcon={<RotateCcw size={16} />}
                className="w-full justify-center"
              >
                Nouveau document
              </Button>
              <Button
                variant="ghost" size="md"
                onClick={() => navigate('/documents')}
                leftIcon={<FileText size={16} />}
                className="w-full justify-center"
              >
                Mes documents
              </Button>
            </div>
          </div>

          <div className="card p-5 bg-gradient-to-br from-indigo-50 to-purple-50/50 dark:from-indigo-900/20 dark:to-purple-900/10 border-indigo-100 dark:border-indigo-800/30">
            <div className="flex items-start gap-2.5">
              <Sparkles size={16} className="text-indigo-500 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-indigo-800 dark:text-indigo-200">
                  Document généré par SmartFormat IA
                </p>
                <p className="text-xs text-indigo-600/70 dark:text-indigo-400/70 mt-1 leading-relaxed">
                  Formaté selon les normes académiques avec LLaMA 3.3 70B.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  )
}
