import { Check } from 'lucide-react'

const STEPS = [
  { label: 'Upload' },
  { label: 'Analyse' },
  { label: 'Infos' },
  { label: 'Configuration' },
  { label: 'Génération' },
  { label: 'Résultat' },
]

export function WorkflowStepper({ currentStep = 0 }) {
  return (
    <div className="mb-7 w-full overflow-x-auto pb-1">
      <div className="flex min-w-[620px] items-center sm:min-w-0">
        {STEPS.map((step, index) => {
          const isDone = index < currentStep
          const isActive = index === currentStep
          const isLast = index === STEPS.length - 1
          return (
            <div key={step.label} className="flex flex-1 items-center last:flex-none">
              <div className="flex shrink-0 flex-col items-center gap-1.5">
                <div className={`grid h-8 w-8 place-items-center rounded-full text-xs font-black transition-all duration-300 ${
                  isDone
                    ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20'
                    : isActive
                      ? 'bg-blue-50 text-blue-700 ring-2 ring-blue-500 ring-offset-2 ring-offset-slate-50 dark:bg-blue-400/10 dark:text-blue-200 dark:ring-blue-400 dark:ring-offset-slate-950'
                      : 'bg-slate-100 text-slate-400 dark:bg-slate-800 dark:text-slate-500'
                }`}>
                  {isDone ? <Check size={14} /> : index + 1}
                </div>
                <span className={`text-[10px] font-black ${isActive ? 'text-blue-600 dark:text-blue-300' : isDone ? 'text-slate-600 dark:text-slate-300' : 'text-slate-400 dark:text-slate-500'}`}>{step.label}</span>
              </div>
              {!isLast && (
                <div className="mx-2 -mt-5 h-0.5 flex-1 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                  <div className={`h-full rounded-full transition-all duration-500 ${isDone ? 'w-full bg-blue-500' : 'w-0 bg-blue-500'}`} />
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
