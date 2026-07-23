export function PageContainer({ children, className = '', maxWidth = 'max-w-6xl' }) {
  return <div className={`${maxWidth} mx-auto w-full px-4 py-5 sm:px-6 sm:py-6 ${className}`}>{children}</div>
}

export function PageHeader({ title, subtitle, action, eyebrow }) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div className="min-w-0">
        {eyebrow && <div className="mb-2 text-xs font-black uppercase tracking-[0.18em] text-blue-600 dark:text-blue-300">{eyebrow}</div>}
        <h2 className="text-2xl font-black tracking-tight text-slate-950 dark:text-white sm:text-3xl">{title}</h2>
        {subtitle && <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500 dark:text-slate-400">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  )
}
