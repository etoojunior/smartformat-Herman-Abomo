import { NavLink, useNavigate } from 'react-router-dom'
import {
  FileText, Plus,
  Sun, Moon, Sparkles, ChevronLeft, ChevronRight,
  Zap
} from 'lucide-react'
import { useTheme } from '../../context/ThemeContext'
import { useState } from 'react'

const navItems = [
  { to: '/', icon: Sparkles, label: 'Générer un document', end: true },
  { to: '/documents', icon: FileText, label: 'Mes documents' },
]

export function Sidebar() {
  const { isDark, toggleTheme } = useTheme()
  const [collapsed, setCollapsed] = useState(false)
  const navigate = useNavigate()

  return (
    <aside
      className={`
        fixed left-0 top-0 h-full z-30 flex flex-col
        bg-white dark:bg-slate-900
        border-r border-slate-100 dark:border-slate-800
        sidebar-transition
        ${collapsed ? 'w-[72px]' : 'w-[260px]'}
      `}
    >
      {/* Logo */}
      <div className={`flex items-center gap-3 px-4 py-5 border-b border-slate-100 dark:border-slate-800 overflow-hidden`}>
        <div className="w-9 h-9 rounded-xl step-active flex items-center justify-center flex-shrink-0 shadow-glow">
          <Sparkles size={18} className="text-white" />
        </div>
        {!collapsed && (
          <div className="animate-fade-in overflow-hidden">
            <span className="font-display font-700 text-slate-900 dark:text-white text-lg leading-none">
              Smart<span className="text-indigo-600">Format</span>
            </span>
            <p className="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5 font-mono uppercase tracking-wider">
              IA académique
            </p>
          </div>
        )}
      </div>

      {/* Quick action */}
      {!collapsed && (
        <div className="px-3 pt-4 pb-2">
          <button
            onClick={() => navigate('/')}
            className="w-full flex items-center gap-2.5 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium transition-all duration-200 shadow-sm hover:shadow-glow group"
          >
            <Plus size={16} className="flex-shrink-0" />
            <span>Nouveau document</span>
            <Zap size={12} className="ml-auto opacity-60 group-hover:opacity-100 transition-opacity" />
          </button>
        </div>
      )}

      {collapsed && (
        <div className="px-3 pt-4 pb-2">
          <button
            onClick={() => navigate('/')}
            className="w-full flex items-center justify-center p-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white transition-all duration-200 shadow-sm hover:shadow-glow"
          >
            <Plus size={18} />
          </button>
        </div>
      )}

      {/* Nav */}
      <nav className="flex-1 px-3 py-2 flex flex-col gap-0.5">
        {!collapsed && (
          <p className="text-[10px] font-600 uppercase tracking-widest text-slate-400 dark:text-slate-600 px-3 py-2">
            Navigation
          </p>
        )}
        {navItems.map(({ to, icon: Icon, label, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group overflow-hidden
              ${isActive
                ? 'bg-indigo-50 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-300'
                : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-slate-100'
              }`
            }
          >
            {({ isActive }) => (
              <>
                <Icon
                  size={18}
                  className={`flex-shrink-0 transition-transform duration-200 group-hover:scale-110
                    ${isActive ? 'text-indigo-600 dark:text-indigo-400' : ''}`}
                />
                {!collapsed && <span className="truncate animate-fade-in">{label}</span>}
                {!collapsed && isActive && (
                  <span className="ml-auto w-1.5 h-1.5 rounded-full bg-indigo-500 flex-shrink-0" />
                )}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Bottom controls */}
      <div className="px-3 py-4 border-t border-slate-100 dark:border-slate-800 flex flex-col gap-1">
        {/* Theme toggle */}
        <button
          onClick={toggleTheme}
          className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200
            text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-slate-100`}
        >
          {isDark ? (
            <Sun size={18} className="flex-shrink-0 text-amber-500" />
          ) : (
            <Moon size={18} className="flex-shrink-0 text-indigo-400" />
          )}
          {!collapsed && (
            <span className="animate-fade-in">
              {isDark ? 'Mode clair' : 'Mode sombre'}
            </span>
          )}
        </button>

        {/* Collapse button */}
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200
            text-slate-500 dark:text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          {collapsed ? (
            <ChevronRight size={18} className="flex-shrink-0" />
          ) : (
            <>
              <ChevronLeft size={18} className="flex-shrink-0" />
              <span className="animate-fade-in text-xs">Réduire</span>
            </>
          )}
        </button>
      </div>
    </aside>
  )
}
