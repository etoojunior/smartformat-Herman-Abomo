export function ProgressBar({ value = 0, max = 100, label, showPercent = true, color = 'indigo', animated = false, className = '' }) {
  const percent = Math.min(100, Math.max(0, (value / max) * 100))
  const colors = {
    indigo: 'bg-indigo-500', green: 'bg-emerald-500', amber: 'bg-amber-500', red: 'bg-red-500', blue: 'bg-blue-500',
  }

  return (
    <div className={`w-full ${className}`}>
      {(label || showPercent) && (
        <div className="mb-1.5 flex items-center justify-between">
          {label && <span className="text-xs font-bold text-slate-600 dark:text-slate-300">{label}</span>}
          {showPercent && <span className="text-xs font-mono font-bold text-slate-400 dark:text-slate-500">{Math.round(percent)}%</span>}
        </div>
      )}
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200/90 dark:bg-slate-800">
        <div
          className={`${animated ? 'progress-shimmer' : colors[color] || colors.indigo} h-full rounded-full transition-all duration-700 ease-out`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  )
}
