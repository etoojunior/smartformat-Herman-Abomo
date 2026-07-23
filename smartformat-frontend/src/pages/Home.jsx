import { useNavigate } from 'react-router-dom'
import { ArrowRight, CheckCircle2, FileText, Layers3, ShieldCheck, Sparkles } from 'lucide-react'
import { Button } from '../components/ui/Button'
import { SmartHero } from '../components/ui/SmartHero'
import { useAuth } from '../context/AuthContext'

const features = [
  { icon: ShieldCheck, title: 'Document respecté', text: 'SmartFormat conserve la structure, le contenu réel, les tableaux, figures et légendes.' },
  { icon: Layers3, title: 'Mise en forme académique', text: 'Les grandes sections, titres, styles et espacements sont harmonisés proprement.' },
  { icon: FileText, title: 'Workflow clair', text: 'Upload, analyse, informations manquantes, configuration, génération puis résultat.' },
  { icon: CheckCircle2, title: 'Export propre', text: 'Le rendu final reste compatible avec le backend existant et les exports prévus.' },
]

export function Home() {
  const navigate = useNavigate()
  const { isAuthenticated, user } = useAuth()
  const displayName = user?.full_name || user?.name || user?.email || 'utilisateur'
  return (
    <div className="px-4 py-5 sm:px-6 lg:px-8">
      <main className="mx-auto max-w-7xl">
        <SmartHero 
          badge="SmartFormat"
          title="Mise en forme intelligente"
          subtitle="Optimisez la présentation de vos documents DOCX sans en altérer le contenu. SmartFormat applique automatiquement une mise en forme rigoureuse, cohérente et prête à l'export."
          action={
            <Button variant="primary" size="xl" onClick={() => navigate(isAuthenticated ? '/upload' : '/login')} rightIcon={<ArrowRight size={18} />} className="w-full sm:w-auto">
              Commencer maintenant
            </Button>
          }
        />

        {isAuthenticated && (
          <section className="mt-8 rounded-[1.75rem] border border-blue-100 bg-white/75 p-5 shadow-sm dark:border-blue-400/10 dark:bg-white/5 sm:p-6">
            <h2 className="text-xl font-black text-slate-950 dark:text-white">Bienvenue, {displayName}</h2>
            <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">Votre session est active. Vous pouvez accéder au dashboard, générer un document et retrouver votre historique.</p>
            <div className="mt-4 flex flex-col gap-2 sm:flex-row">
              <Button variant="primary" onClick={() => navigate('/dashboard')} rightIcon={<ArrowRight size={14} />}>Aller au dashboard</Button>
              <Button variant="outline" onClick={() => navigate('/upload')}>Nouveau document</Button>
            </div>
          </section>
        )}

        <section className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(({ icon: Icon, title, text }, i) => (
            <div key={title} className="card-hover p-5 animate-fade-up" style={{ animationDelay: `${i * 70}ms` }}>
              <div className="mb-4 grid h-11 w-11 place-items-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300">
                <Icon size={20} />
              </div>
              <h3 className="text-sm font-black text-slate-900 dark:text-white">{title}</h3>
              <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">{text}</p>
            </div>
          ))}
        </section>

        <section className="mt-8 rounded-[1.75rem] border border-blue-100 bg-blue-50/60 p-5 dark:border-blue-400/10 dark:bg-blue-500/10 sm:p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <div className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-white text-blue-600 shadow-sm dark:bg-white/10 dark:text-blue-300">
                <Sparkles size={18} />
              </div>
              <div>
                <h2 className="font-black text-slate-950 dark:text-white">Pensé pour des documents déjà existants</h2>
                <p className="mt-1 text-sm leading-6 text-slate-600 dark:text-slate-300">L’objectif n’est pas d’inventer un nouveau document, mais de mieux présenter celui que l’utilisateur fournit.</p>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}
