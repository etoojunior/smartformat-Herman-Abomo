export function ProgressBar({ value = 0, max = 100, label, showPercent = true, color = 'indigo', animated = false, className = '' }) {
  const percent = Math.min(100, Math.max(0, (value / max) * 100))

  const colors = {
    indigo: 'bg-indigo-500',
    green: 'bg-emerald-500',
    amber: 'bg-amber-500',
    red: 'bg-red-500',
  }

  return (
    <div className={`w-full ${className}`}>
      {(label || showPercent) && (
        <div className="flex justify-between items-center mb-1.5">
          {label && <span className="text-xs font-medium text-slate-600 dark:text-slate-400">{label}</span>}
          {showPercent && (
            <span className="text-xs font-mono font-medium text-slate-500 dark:text-slate-400">
              {Math.round(percent)}%
            </span>
          )}
        </div>
      )}
      <div className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ease-out ${animated ? 'progress-shimmer' : colors[color]}`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  )
}
