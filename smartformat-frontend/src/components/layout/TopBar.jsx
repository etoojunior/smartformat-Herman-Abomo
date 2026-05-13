import { useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, Bell, HelpCircle } from 'lucide-react'

const titles = {
  '/': 'Générer un document',
  '/documents': 'Mes documents',
  '/dashboard': 'Dashboard',
  '/upload': 'Upload manuel',
  '/analyze': 'Analyse IA',
  '/improve': 'Amélioration IA',
  '/missing': 'Informations manquantes',
  '/configure': 'Paramétrage',
  '/generate': 'Génération',
  '/result': 'Résultat',
}

export function TopBar() {
  const location = useLocation()
  const navigate = useNavigate()

  const path = '/' + location.pathname.split('/')[1]
  const title = titles[path] || 'SmartFormat'
  const canGoBack = location.pathname !== '/' && location.pathname !== '/documents'

  return (
    <header className="h-16 flex items-center justify-between px-6 bg-white/90 dark:bg-slate-900/90 backdrop-blur-sm border-b border-slate-100 dark:border-slate-800 sticky top-0 z-20">
      <div className="flex items-center gap-3">
        {canGoBack && (
          <button
            onClick={() => navigate(-1)}
            className="flex items-center justify-center w-8 h-8 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-all"
          >
            <ArrowLeft size={18} />
          </button>
        )}
        <div>
          <h1 className="font-display font-600 text-slate-900 dark:text-white text-base leading-none">
            {title}
          </h1>
          <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">
            SmartFormat — Génération IA
          </p>
        </div>
      </div>

      <div className="flex items-center gap-1">
        <button className="flex items-center justify-center w-9 h-9 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-all">
          <HelpCircle size={18} />
        </button>
      </div>
    </header>
  )
}
