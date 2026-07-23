import { NavLink } from 'react-router-dom'
import {
  Activity, Bell, ChevronLeft, ChevronRight, FileText, Home, LayoutDashboard, LogIn, Moon, PanelLeftClose,
  PanelLeftOpen, Plus, Settings, ShieldCheck, Sun, X
} from 'lucide-react'
import { useTheme } from '../../context/ThemeContext'
import { useAuth } from '../../context/AuthContext'

const publicNavItems = [
  { to: '/', icon: Home, label: 'Accueil' },
]

const userNavItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/upload', icon: Plus, label: 'Nouveau document' },
  { to: '/documents', icon: FileText, label: 'Mes documents' },
  { to: '/notifications', icon: Bell, label: 'Notifications' },
  { to: '/settings', icon: Settings, label: 'Profil' },
]

const adminNavItems = [
  { to: '/history', icon: Activity, label: 'Historique admin' },
]

export function Sidebar({ collapsed, setCollapsed, mobileOpen, setMobileOpen }) {
  const { isDark, toggleTheme } = useTheme()
  const { isAuthenticated, isAdmin } = useAuth()
  const widthClass = collapsed ? 'lg:w-[84px]' : 'lg:w-[248px]'
  const navItems = [
    ...publicNavItems,
    ...(isAuthenticated ? userNavItems : [{ to: '/login', icon: LogIn, label: 'Connexion' }]),
    ...(isAuthenticated && isAdmin ? adminNavItems : []),
  ]

  return (
    <>
      <div
        className={`fixed inset-0 z-40 bg-slate-950/45 backdrop-blur-sm transition-opacity lg:hidden ${mobileOpen ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'}`}
        onClick={() => setMobileOpen(false)}
      />

      <aside className={`sidebar-shell fixed left-0 top-0 z-50 h-full w-[280px] ${widthClass} ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'} flex flex-col transition-all duration-300`}>
        <div className={`flex items-center ${collapsed ? 'lg:justify-center' : 'justify-between'} gap-3 px-4 py-4 border-b border-slate-200/80 dark:border-blue-400/10`}>
          <NavLink to="/" className="flex items-center gap-3 min-w-0">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-blue-600 to-sky-400 text-white shadow-lg shadow-blue-600/20">
              <FileText size={18} />
            </div>
            <span className={`font-black tracking-tight text-slate-950 dark:text-white ${collapsed ? 'lg:hidden' : ''}`}>
              Smart<span className="text-blue-600 dark:text-sky-300">Format</span>
            </span>
          </NavLink>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="grid h-9 w-9 place-items-center rounded-xl text-slate-500 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10 lg:hidden"
            aria-label="Fermer le menu"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `group relative flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-bold transition-all ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20'
                    : 'text-slate-500 hover:bg-blue-50 hover:text-blue-700 dark:text-slate-400 dark:hover:bg-white/10 dark:hover:text-white'
                } ${collapsed ? 'lg:justify-center' : ''}`
              }
              title={collapsed ? label : undefined}
            >
              <Icon size={18} className="shrink-0" />
              <span className={`${collapsed ? 'lg:hidden' : ''}`}>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className={`px-3 pb-3 ${collapsed ? 'lg:hidden' : ''}`}>
          <div className="rounded-3xl border border-blue-100 bg-blue-50/80 p-3 dark:border-blue-400/10 dark:bg-blue-500/10">
            <div className="flex items-center gap-2 text-xs font-black text-blue-700 dark:text-blue-200">
              <ShieldCheck size={14} /> {isAuthenticated ? 'Session sécurisée' : 'Connexion requise'}
            </div>
            <p className="mt-2 text-[11px] leading-5 text-slate-500 dark:text-slate-400">
              {isAuthenticated
                ? isAdmin
                  ? 'Mode admin : historique global accessible sans exposer les données aux utilisateurs simples.'
                  : 'Vos documents, notifications et profil sont liés uniquement à votre compte.'
                : 'Connectez-vous pour générer, suivre et retrouver vos documents.'}
            </p>
          </div>
        </div>

        <div className="mt-auto space-y-2 border-t border-slate-200/80 px-3 py-4 dark:border-blue-400/10">
          <button
            type="button"
            onClick={toggleTheme}
            className={`flex w-full items-center gap-3 rounded-2xl px-3 py-3 text-sm font-bold text-slate-600 transition hover:bg-blue-50 hover:text-blue-700 dark:text-slate-300 dark:hover:bg-white/10 dark:hover:text-white ${collapsed ? 'lg:justify-center' : ''}`}
            title={collapsed ? (isDark ? 'Mode clair' : 'Mode sombre') : undefined}
          >
            {isDark ? <Sun size={18} className="text-amber-400" /> : <Moon size={18} />}
            <span className={`${collapsed ? 'lg:hidden' : ''}`}>{isDark ? 'Mode clair' : 'Mode sombre'}</span>
          </button>

          <button
            type="button"
            onClick={() => setCollapsed(v => !v)}
            className={`hidden w-full items-center gap-3 rounded-2xl px-3 py-3 text-sm font-bold text-slate-600 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10 lg:flex ${collapsed ? 'justify-center' : ''}`}
            title={collapsed ? 'Déplier la sidebar' : 'Réduire la sidebar'}
          >
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            <span className={`${collapsed ? 'hidden' : ''}`}>Réduire</span>
            {!collapsed && <ChevronLeft size={14} className="ml-auto" />}
            {collapsed && <ChevronRight size={14} className="hidden" />}
          </button>
        </div>
      </aside>
    </>
  )
}
