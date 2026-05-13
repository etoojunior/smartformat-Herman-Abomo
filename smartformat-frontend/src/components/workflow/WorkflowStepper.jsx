import { Check } from 'lucide-react'

const STEPS = [
  { label: 'Upload', short: '1' },
  { label: 'Analyse', short: '2' },
  { label: 'Amélioration', short: '3' },
  { label: 'Infos', short: '4' },
  { label: 'Paramétrage', short: '5' },
  { label: 'Génération', short: '6' },
  { label: 'Résultat', short: '7' },
]

export function WorkflowStepper({ currentStep = 0 }) {
  return (
    <div className="w-full mb-8">
      <div className="flex items-center">
        {STEPS.map((step, index) => {
          const isDone = index < currentStep
          const isActive = index === currentStep
          const isLast = index === STEPS.length - 1

          return (
            <div key={index} className="flex items-center flex-1 last:flex-none">
              {/* Step circle */}
              <div className="flex flex-col items-center gap-1.5 flex-shrink-0">
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-600 transition-all duration-300
                    ${isDone
                      ? 'step-active text-white shadow-glow'
                      : isActive
                        ? 'bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-300 ring-2 ring-indigo-500 ring-offset-2 dark:ring-offset-slate-950'
                        : 'bg-slate-200 dark:bg-slate-700 text-slate-400 dark:text-slate-500'
                    }
                  `}
                >
                  {isDone ? <Check size={14} /> : step.short}
                </div>
                <span
                  className={`text-[10px] font-medium hidden sm:block transition-colors duration-200
                    ${isActive
                      ? 'text-indigo-600 dark:text-indigo-400'
                      : isDone
                        ? 'text-slate-600 dark:text-slate-400'
                        : 'text-slate-400 dark:text-slate-600'
                    }
                  `}
                >
                  {step.label}
                </span>
              </div>

              {/* Connector line */}
              {!isLast && (
                <div className="flex-1 h-0.5 mx-1 sm:mx-2 relative overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700 -mt-5 sm:-mt-5">
                  <div
                    className="h-full rounded-full transition-all duration-500 step-line"
                    style={{ width: isDone ? '100%' : '0%' }}
                  />
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
