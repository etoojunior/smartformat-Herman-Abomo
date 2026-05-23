import { useNavigate } from 'react-router-dom'
import { Upload, FileText, Sparkles, ArrowRight, Clock, TrendingUp, Zap, BookOpen, GraduationCap, FileCheck , Search, Settings} from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useLocalStorage } from '../hooks/useLocalStorage'

const docTypeLabels = {
  memoire: { label: 'Mémoire', icon: GraduationCap, color: 'indigo' },
  rapport_stage: { label: 'Rapport de stage', icon: Briefcase, color: 'blue' },
  rapport_projet: { label: 'Rapport de projet', icon: FileCheck, color: 'purple' },
  expose: { label: 'Exposé', icon: BookOpen, color: 'green' },
  demande: { label: 'Demande', icon: FileText, color: 'amber' },
}

function Briefcase(props) {
  return <FileText {...props} />
}

const QUICK_ACTIONS = [
  {
    icon: Upload,
    title: 'Nouveau document',
    description: 'Uploadez un document pour le formater avec l\'IA',
    to: '/upload',
    color: 'bg-indigo-600 hover:bg-indigo-700',
    textColor: 'text-white',
    primary: true,
  },
  {
    icon: FileText,
    title: 'Mes documents',
    description: 'Consultez votre historique de documents générés',
    to: '/documents',
    color: 'bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700',
    textColor: 'text-slate-800 dark:text-white',
  },
]

const WORKFLOW_STEPS = [
  { Icon: Upload,   title: 'Upload', desc: 'Déposez votre document brut' },
  { Icon: Search,   title: 'Analyse IA', desc: 'Détection automatique des sections' },
  { Icon: Sparkles, title: 'Amélioration', desc: 'Réécriture et correction IA' },
  { Icon: Settings, title: 'Paramétrage', desc: 'Complétion des infos manquantes' },
  { Icon: Zap,      title: 'Génération', desc: 'Export DOCX académique prêt' },
]

export function Dashboard() {
  const navigate = useNavigate()
  const [recentDocs] = useLocalStorage('smartformat-docs', [])

  return (
    <PageContainer maxWidth="max-w-6xl">
      {/* Hero */}
      <div className="relative overflow-hidden rounded-2xl mb-8 p-8
        bg-gradient-to-br from-indigo-600 via-indigo-700 to-purple-700
        dark:from-indigo-800 dark:via-indigo-900 dark:to-purple-900">
        {/* Background pattern */}
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-0 right-0 w-64 h-64 rounded-full bg-white blur-3xl translate-x-16 -translate-y-16" />
          <div className="absolute bottom-0 left-0 w-48 h-48 rounded-full bg-purple-300 blur-2xl -translate-x-8 translate-y-8" />
        </div>

        <div className="relative z-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 rounded-xl bg-white/20 flex items-center justify-center">
                <Sparkles size={16} className="text-white" />
              </div>
              <span className="text-indigo-200 text-sm font-medium">SmartFormat IA</span>
            </div>
            <h2 className="text-3xl font-display font-700 text-white mb-2 leading-tight">
              Génération intelligente<br />
              <span className="text-indigo-200">de documents académiques</span>
            </h2>
            <p className="text-indigo-200/80 text-sm max-w-md leading-relaxed">
              Uploadez votre document brut et laissez l'IA le transformer en un document académique
              parfaitement formaté en quelques clics.
            </p>
          </div>
          <div className="flex flex-col gap-3 flex-shrink-0">
            <Button
              variant="primary"
              size="lg"
              onClick={() => navigate('/upload')}
              className="bg-white text-indigo-700 hover:bg-indigo-50 shadow-lg hover:shadow-glow"
              leftIcon={<Upload size={18} />}
            >
              Commencer
            </Button>
            <Button
              variant="ghost"
              size="md"
              onClick={() => navigate('/documents')}
              className="text-indigo-200 hover:bg-white/10 hover:text-white"
              leftIcon={<FileText size={16} />}
            >
              Mes documents
            </Button>
          </div>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Documents générés', value: recentDocs.length, icon: FileCheck, color: 'text-indigo-500', bg: 'bg-indigo-50 dark:bg-indigo-900/20' },
          { label: 'Types supportés', value: '5', icon: BookOpen, color: 'text-purple-500', bg: 'bg-purple-50 dark:bg-purple-900/20' },
          { label: 'Modèle IA', value: 'LLaMA 3.3', icon: Sparkles, color: 'text-emerald-500', bg: 'bg-emerald-50 dark:bg-emerald-900/20' },
          { label: 'Export', value: 'DOCX', icon: Zap, color: 'text-amber-500', bg: 'bg-amber-50 dark:bg-amber-900/20' },
        ].map(({ label, value, icon: Icon, color, bg }) => (
          <div key={label} className="card p-4 flex items-center gap-3">
            <div className={`w-10 h-10 rounded-xl ${bg} flex items-center justify-center flex-shrink-0`}>
              <Icon size={18} className={color} />
            </div>
            <div>
              <p className="text-lg font-display font-700 text-slate-900 dark:text-white leading-none">
                {value}
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{label}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Workflow */}
        <div className="lg:col-span-2">
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <TrendingUp size={18} className="text-indigo-500" />
              <h3 className="font-display font-600 text-slate-900 dark:text-white">Workflow SmartFormat</h3>
            </div>
            <div className="flex flex-col gap-3">
              {WORKFLOW_STEPS.map((step, i) => (
                <div key={i} className="flex items-center gap-4 group">
                  <div className="flex items-center flex-shrink-0 gap-3">
                    <div className={`w-8 h-8 rounded-xl flex items-center justify-center text-base
                      ${i === 0 ? 'step-active shadow-glow' : 'bg-slate-100 dark:bg-slate-700'}`}>
                      <step.Icon size={18} />
                    </div>
                    {i < WORKFLOW_STEPS.length - 1 && (
                      <div className="w-px h-6 bg-slate-100 dark:bg-slate-700 ml-3.5 -mt-6 absolute" style={{ marginLeft: '15px', marginTop: '20px' }} />
                    )}
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-slate-800 dark:text-slate-200">{step.title}</p>
                    <p className="text-xs text-slate-400 dark:text-slate-500">{step.desc}</p>
                  </div>
                  <Badge variant={i === 0 ? 'indigo' : 'default'} className="text-[10px]">
                    Étape {i + 1}
                  </Badge>
                </div>
              ))}
            </div>
            <div className="mt-5 pt-4 border-t border-slate-100 dark:border-slate-700">
              <Button
                variant="primary"
                size="md"
                onClick={() => navigate('/upload')}
                className="w-full justify-center"
                leftIcon={<Zap size={16} />}
              >
                Démarrer maintenant
              </Button>
            </div>
          </div>
        </div>

        {/* Document types + Recent */}
        <div className="flex flex-col gap-4">
          <div className="card p-5">
            <div className="flex items-center gap-2 mb-4">
              <BookOpen size={16} className="text-indigo-500" />
              <h3 className="font-display font-600 text-slate-900 dark:text-white text-sm">Types de documents</h3>
            </div>
            <div className="flex flex-col gap-2">
              {Object.entries(docTypeLabels).map(([key, { label, color }]) => (
                <button
                  key={key}
                  onClick={() => navigate('/upload')}
                  className="flex items-center justify-between px-3 py-2.5 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors group"
                >
                  <span className="text-sm text-slate-700 dark:text-slate-300 font-medium">{label}</span>
                  <ArrowRight size={14} className="text-slate-300 dark:text-slate-600 group-hover:text-indigo-500 transition-colors" />
                </button>
              ))}
            </div>
          </div>

          {recentDocs.length > 0 && (
            <div className="card p-5">
              <div className="flex items-center gap-2 mb-4">
                <Clock size={16} className="text-indigo-500" />
                <h3 className="font-display font-600 text-slate-900 dark:text-white text-sm">Récents</h3>
              </div>
              <div className="flex flex-col gap-2">
                {recentDocs.slice(0, 3).map((doc, i) => (
                  <div key={i} className="flex items-center gap-2 py-1.5">
                    <FileText size={14} className="text-indigo-400 flex-shrink-0" />
                    <span className="text-sm text-slate-600 dark:text-slate-400 truncate">{doc.filename}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  )
}
