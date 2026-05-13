export function PageContainer({ children, className = '', maxWidth = 'max-w-5xl' }) {
  return (
    <main className="flex-1 overflow-auto">
      <div className={`${maxWidth} mx-auto px-6 py-8 ${className}`}>
        {children}
      </div>
    </main>
  )
}

export function PageHeader({ title, subtitle, action }) {
  return (
    <div className="flex items-start justify-between mb-8">
      <div>
        <h2 className="text-2xl font-display font-700 text-slate-900 dark:text-white">{title}</h2>
        {subtitle && <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{subtitle}</p>}
      </div>
      {action && <div className="flex-shrink-0 ml-4">{action}</div>}
    </div>
  )
}
