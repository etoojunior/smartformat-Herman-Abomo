const variants = {
  default: 'border-slate-200 bg-slate-100 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300',
  indigo: 'border-indigo-200 bg-indigo-50 text-indigo-700 dark:border-indigo-400/20 dark:bg-indigo-400/10 dark:text-indigo-200',
  green: 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-400/20 dark:bg-emerald-400/10 dark:text-emerald-200',
  amber: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-400/20 dark:bg-amber-400/10 dark:text-amber-200',
  red: 'border-red-200 bg-red-50 text-red-700 dark:border-red-400/20 dark:bg-red-400/10 dark:text-red-200',
  blue: 'border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-400/20 dark:bg-blue-400/10 dark:text-blue-200',
  purple: 'border-purple-200 bg-purple-50 text-purple-700 dark:border-purple-400/20 dark:bg-purple-400/10 dark:text-purple-200',
}

const dots = {
  default: 'bg-slate-400', indigo: 'bg-indigo-500', green: 'bg-emerald-500',
  amber: 'bg-amber-500', red: 'bg-red-500', blue: 'bg-blue-500', purple: 'bg-purple-500',
}

export function Badge({ children, variant = 'default', className = '', dot = false }) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-extrabold leading-none ${variants[variant] || variants.default} ${className}`}>
      {dot && <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${dots[variant] || dots.default}`} />}
      {children}
    </span>
  )
}
