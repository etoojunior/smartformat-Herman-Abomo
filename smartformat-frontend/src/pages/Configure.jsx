import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Settings, Sparkles, AlertTriangle, ArrowRight, RefreshCw } from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { DynamicForm } from '../components/workflow/DynamicForm'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Spinner } from '../components/ui/Spinner'
import { useWorkflow } from '../context/WorkflowContext'
import { getForm } from '../services/api'
import { useToast } from '../components/ui/Toast'

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire', rapport_stage: 'Rapport de stage',
  rapport_projet: 'Rapport de projet', expose: 'Exposé académique', demande: 'Demande',
}

export function Configure() {
  const navigate = useNavigate()
  const toast = useToast()
  const {
    state: { documentType, foundData, missingFields, formData },
    setFormDefinition, setFormData, setStep,
  } = useWorkflow()

  const [formDef, setFormDef] = useState(null)
  const [values, setValues] = useState({})
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (documentType) loadForm()
  }, [documentType])

  const loadForm = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getForm(documentType)
      setFormDef(data)
      setFormDefinition(data)

      // Normalize foundData — may be array of objects from backend
      const normalizedFound = Array.isArray(foundData)
        ? foundData.reduce((acc, item) => {
            if (item && typeof item === 'object') {
              const key = item.name || item.field || ''
              const val = item.current_value ?? item.value ?? ''
              if (key && val) acc[key] = val
            }
            return acc
          }, {})
        : (foundData || {})

      // Prefill with detected data
      const prefilled = {}
      data.fields?.forEach(field => {
        const detected = normalizedFound[field.name]
        if (detected && typeof detected !== 'object') {
          prefilled[field.name] = detected
        } else if (formData[field.name]) {
          prefilled[field.name] = formData[field.name]
        }
      })
      setValues(prefilled)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const validate = () => {
    const newErrors = {}
    formDef?.fields?.forEach(field => {
      if (field.required && !values[field.name]) {
        newErrors[field.name] = 'Ce champ est requis'
      }
    })
    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleContinue = () => {
    if (!validate()) {
      toast('Veuillez remplir les champs obligatoires', 'warning')
      return
    }
    setFormData(values)
    setStep(5)
    navigate('/generate')
  }

  const requiredFields = formDef?.fields?.filter(f => f.required) || []
  const optionalFields = formDef?.fields?.filter(f => !f.required) || []
  const filledRequired = requiredFields.filter(f => values[f.name]).length
  const prefillCount = Object.keys(values).filter(k => values[k]).length

  return (
    <PageContainer>
      <WorkflowStepper currentStep={4} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 flex flex-col gap-4">
          {/* Header */}
          <div className="card p-5">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                  <Settings size={18} className="text-purple-600 dark:text-purple-400" />
                </div>
                <div>
                  <h3 className="font-display font-600 text-slate-900 dark:text-white">
                    Paramétrage du document
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    {DOC_TYPE_NAMES[documentType] || documentType} — Complétez les informations
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {prefillCount > 0 && (
                  <Badge variant="indigo" dot>{prefillCount} auto-remplis</Badge>
                )}
                {missingFields.length > 0 && (
                  <Badge variant="amber" dot>{missingFields.length} manquants</Badge>
                )}
              </div>
            </div>
          </div>

          {/* Form */}
          <div className="card p-6">
            {loading ? (
              <div className="flex flex-col items-center gap-4 py-12">
                <Spinner size="lg" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Chargement du formulaire...</p>
              </div>
            ) : error ? (
              <div className="flex flex-col items-center gap-3 py-10 text-center">
                <AlertTriangle size={24} className="text-amber-500" />
                <p className="text-sm text-slate-600 dark:text-slate-400">{error}</p>
                <Button variant="outline" size="sm" onClick={loadForm} leftIcon={<RefreshCw size={14} />}>
                  Réessayer
                </Button>
              </div>
            ) : formDef ? (
              <div>
                {prefillCount > 0 && (
                  <div className="flex items-center gap-2 px-4 py-3 rounded-xl bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-100 dark:border-indigo-800/30 mb-5">
                    <Sparkles size={14} className="text-indigo-500 flex-shrink-0" />
                    <p className="text-xs text-indigo-700 dark:text-indigo-300">
                      <strong>{prefillCount} champ(s)</strong> ont été pré-remplis automatiquement par l'IA depuis votre document.
                    </p>
                  </div>
                )}

                {requiredFields.length > 0 && (
                  <div className="mb-6">
                    <div className="flex items-center gap-2 mb-4">
                      <span className="text-xs font-600 uppercase tracking-wider text-red-500">Champs obligatoires</span>
                      <span className="text-xs text-slate-400">({filledRequired}/{requiredFields.length})</span>
                    </div>
                    <DynamicForm
                      fields={requiredFields}
                      values={values}
                      onChange={setValues}
                      errors={errors}
                    />
                  </div>
                )}

                {optionalFields.length > 0 && (
                  <div>
                    <div className="flex items-center gap-2 mb-4">
                      <span className="text-xs font-600 uppercase tracking-wider text-slate-400">Champs optionnels</span>
                    </div>
                    <DynamicForm
                      fields={optionalFields}
                      values={values}
                      onChange={setValues}
                      errors={errors}
                    />
                  </div>
                )}
              </div>
            ) : null}
          </div>

          {error && (
            <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-700/50 text-red-600 dark:text-red-400 text-sm">
              <AlertTriangle size={16} className="flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
        </div>

        {/* Right panel */}
        <div className="flex flex-col gap-4">
          <div className="card p-5">
            <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-4">Actions</h4>
            <Button
              variant="primary" size="lg"
              onClick={handleContinue}
              disabled={loading || !formDef}
              leftIcon={<Sparkles size={16} />}
              className="w-full justify-center"
            >
              Générer le document →
            </Button>
          </div>

          {formDef && (
            <div className="card p-5">
              <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-3">Progression</h4>
              <div className="flex flex-col gap-2">
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500 dark:text-slate-400">Obligatoires remplis</span>
                  <span className="font-medium text-slate-700 dark:text-slate-300">
                    {filledRequired}/{requiredFields.length}
                  </span>
                </div>
                <div className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full bg-indigo-500 transition-all duration-500"
                    style={{ width: requiredFields.length > 0 ? `${(filledRequired / requiredFields.length) * 100}%` : '100%' }}
                  />
                </div>
                <div className="flex justify-between text-sm mt-1">
                  <span className="text-slate-500 dark:text-slate-400">Optionnels remplis</span>
                  <span className="font-medium text-slate-700 dark:text-slate-300">
                    {optionalFields.filter(f => values[f.name]).length}/{optionalFields.length}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  )
}
