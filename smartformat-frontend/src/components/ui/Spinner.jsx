export function Spinner({ size = 'md', className = '' }) {
  const sizes = {
    sm: 'w-4 h-4 border-2',
    md: 'w-6 h-6 border-2',
    lg: 'w-10 h-10 border-3',
    xl: 'w-16 h-16 border-4',
  }

  return (
    <div
      className={`${sizes[size]} rounded-full border-indigo-200 dark:border-indigo-900 border-t-indigo-600 dark:border-t-indigo-400 animate-spin ${className}`}
    />
  )
}

export function SpinnerOverlay({ message = 'Chargement...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-4">
      <Spinner size="lg" />
      <p className="text-sm text-slate-500 dark:text-slate-400 animate-pulse">{message}</p>
    </div>
  )
}
