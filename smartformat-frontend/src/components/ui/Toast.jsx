import { createContext, useCallback, useContext, useState } from 'react'
import { AlertTriangle, CheckCircle, Info, X, XCircle } from 'lucide-react'

const ToastContext = createContext()
let toastId = 0

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const addToast = useCallback((message, type = 'info', duration = 4000) => {
    const id = ++toastId
    setToasts(prev => [...prev, { id, message, type }])
    setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), duration)
  }, [])
  const removeToast = (id) => setToasts(prev => prev.filter(t => t.id !== id))

  return (
    <ToastContext.Provider value={{ addToast }}>
      {children}
      <div className="pointer-events-none fixed bottom-5 right-5 z-50 flex max-w-[calc(100vw-2rem)] flex-col gap-2">
        {toasts.map(toast => <ToastItem key={toast.id} toast={toast} onRemove={removeToast} />)}
      </div>
    </ToastContext.Provider>
  )
}

function ToastItem({ toast, onRemove }) {
  const icons = {
    success: <CheckCircle size={16} className="shrink-0 text-emerald-500" />,
    error: <XCircle size={16} className="shrink-0 text-red-500" />,
    warning: <AlertTriangle size={16} className="shrink-0 text-amber-500" />,
    info: <Info size={16} className="shrink-0 text-blue-500" />,
  }
  const border = { success: 'border-l-emerald-500', error: 'border-l-red-500', warning: 'border-l-amber-500', info: 'border-l-blue-500' }
  return (
    <div className={`pointer-events-auto flex min-w-[280px] max-w-[360px] items-start gap-3 rounded-2xl border border-slate-200 border-l-4 bg-white/95 px-4 py-3 text-slate-700 shadow-2xl shadow-slate-900/10 backdrop-blur animate-fade-up dark:border-blue-400/10 dark:bg-slate-900/95 dark:text-slate-200 ${border[toast.type] || border.info}`}>
      {icons[toast.type] || icons.info}
      <p className="flex-1 text-sm leading-relaxed">{toast.message}</p>
      <button onClick={() => onRemove(toast.id)} className="shrink-0 rounded-lg p-1 text-slate-300 transition hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-white/10 dark:hover:text-white"><X size={14} /></button>
    </div>
  )
}

export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used inside ToastProvider')
  return ctx.addToast
}
