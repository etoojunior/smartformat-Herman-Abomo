import { useState } from 'react'
import { ChevronDown, Eye, EyeOff } from 'lucide-react'

const labelClass = 'flex items-center gap-1 text-sm font-bold text-slate-700 dark:text-slate-200'
const helpClass = 'text-xs text-slate-500 dark:text-slate-400'

export function Input({ label, error, hint, required, className = '', type = 'text', ...props }) {
  const [showPassword, setShowPassword] = useState(false)
  const isPassword = type === 'password'
  const inputType = isPassword && showPassword ? 'text' : type

  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label && (
        <label className={labelClass}>
          {label}
          {required && <span className="text-red-500">*</span>}
        </label>
      )}

      {isPassword ? (
        <div className="relative">
          <input className={`input-field pr-12 ${error ? 'input-error' : ''}`} type={inputType} {...props} />
          <button
            type="button"
            onClick={() => setShowPassword(v => !v)}
            className="absolute right-3 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-blue-700 dark:hover:bg-white/10 dark:hover:text-blue-200"
            aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
          >
            {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
          </button>
        </div>
      ) : (
        <input className={`input-field ${error ? 'input-error' : ''}`} type={type} {...props} />
      )}

      {error && <p className="text-xs font-medium text-red-500 dark:text-red-300">{error}</p>}
      {hint && !error && <p className={helpClass}>{hint}</p>}
    </div>
  )
}

export function Textarea({ label, error, hint, required, rows = 4, className = '', ...props }) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label && (
        <label className={labelClass}>
          {label}
          {required && <span className="text-red-500">*</span>}
        </label>
      )}
      <textarea rows={rows} className={`textarea-field ${error ? 'input-error' : ''}`} {...props} />
      {error && <p className="text-xs font-medium text-red-500 dark:text-red-300">{error}</p>}
      {hint && !error && <p className={helpClass}>{hint}</p>}
    </div>
  )
}

export function Select({ label, error, hint, required, options = [], className = '', ...props }) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label && (
        <label className={labelClass}>
          {label}
          {required && <span className="text-red-500">*</span>}
        </label>
      )}
      <div className="relative">
        <select className={`select-field ${error ? 'input-error' : ''}`} {...props}>
          <option value="">Sélectionner...</option>
          {options.map(opt => (
            <option key={opt} value={opt}>{opt}</option>
          ))}
        </select>
        <ChevronDown size={15} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400" />
      </div>
      {error && <p className="text-xs font-medium text-red-500 dark:text-red-300">{error}</p>}
      {hint && !error && <p className={helpClass}>{hint}</p>}
    </div>
  )
}
