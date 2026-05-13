import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, CheckCircle, Search, ArrowRight } from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Spinner } from '../components/ui/Spinner'
import { useWorkflow } from '../context/WorkflowContext'
import { getMissingFields } from '../services/api'
import { useToast } from '../components/ui/Toast'

const FIELD_LABELS = {
  titre: 'Titre du document', etudiant: 'Nom de l\'étudiant', encadreur: 'Encadreur / Directeur',
  annee: 'Année académique', filiere: 'Filière / Spécialité', etablissement: 'Établissement',
  departement: 'Département', ville: 'Ville', pays: 'Pays', date: 'Date',
  matricule: 'Matricule', promotion: 'Promotion', mention: 'Mention',
  entreprise: 'Entreprise', service: 'Service / Département entreprise',
  maitre_stage: 'Maître de stage', duree_stage: 'Durée du stage',
  membres: 'Membres du groupe', theme: 'Thème du document',
  mot_cle: 'Mots-clés', resume_fr: 'Résumé français', resume_en: 'Résumé anglais',
}

export function MissingFields() {
  const navigate = useNavigate()
  const toast = useToast()
  const {
    state: { documentType, improvedSections, sectionsContent },
    setMissingFields, setStep,
  } = useWorkflow()

  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const content = Object.keys(improvedSections).length > 0 ? improvedSections : sectionsContent
  const extractedText = Object.values(content).join('\n\n')

  useEffect(() => {
    if (documentType && extractedText) handleDetect()
  }, [])

  const handleDetect = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getMissingFields(documentType, { text: extractedText })
      setResult(data)
      // Store raw — normalization happens at render time
      setMissingFields({ found: data.found || {}, missing_fields: data.missing_fields || [] })
      toast(`${(data.missing_fields || []).length} champ(s) manquant(s) détecté(s)`, 'info')
    } catch (err) {
      setError(err.message)
      toast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleContinue = () => {
    setStep(4)
    navigate('/configure')
  }

  // Normalize backend response — found can be {} or [{name, label, current_value, ...}]
  // missing_fields can be [] of strings OR [] of objects
  const rawFound = result?.found || {}
  const rawMissing = result?.missing_fields || []

  // Build normalized found: { fieldName: displayValue }
  const found = Array.isArray(rawFound)
    ? rawFound.reduce((acc, item) => {
        if (item && typeof item === 'object') {
          const key = item.name || item.field || String(item)
          const val = item.current_value ?? item.value ?? item.label ?? ''
          if (val) acc[key] = val
        }
        return acc
      }, {})
    : rawFound

  // Build normalized missing: array of strings (field names or labels)
  const missing = rawMissing.map(item => {
    if (typeof item === 'string') return item
    if (item && typeof item === 'object') return item.name || item.field || item.label || JSON.stringify(item)
    return String(item)
  }).filter(Boolean)

  const foundKeys = Object.keys(found).filter(k => {
    const v = found[k]
    return v !== null && v !== undefined && v !== '' && typeof v !== 'object'
  })

  return (
    <PageContainer>
      <WorkflowStepper currentStep={3} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 flex flex-col gap-4">
          <div className="card p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center">
                <Search size={18} className="text-amber-600 dark:text-amber-400" />
              </div>
              <div>
                <h3 className="font-display font-600 text-slate-900 dark:text-white">Informations manquantes</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Détection des champs de couverture manquants
                </p>
              </div>
            </div>
          </div>

          {loading ? (
            <div className="card p-12 flex flex-col items-center gap-4">
              <Spinner size="lg" />
              <p className="text-sm text-slate-500 dark:text-slate-400 animate-pulse">Analyse des informations...</p>
            </div>
          ) : result ? (
            <div className="flex flex-col gap-4">
              {/* Found fields */}
              {foundKeys.length > 0 && (
                <div className="card p-5">
                  <div className="flex items-center gap-2 mb-4">
                    <CheckCircle size={16} className="text-emerald-500" />
                    <h4 className="font-medium text-slate-800 dark:text-slate-200 text-sm">
                      Informations détectées
                    </h4>
                    <Badge variant="green">{foundKeys.length}</Badge>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {foundKeys.map(key => (
                      <div key={key} className="flex items-start gap-2 px-3 py-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-900/10 border border-emerald-100 dark:border-emerald-800/30">
                        <CheckCircle size={13} className="text-emerald-500 flex-shrink-0 mt-0.5" />
                        <div className="min-w-0">
                          <p className="text-xs font-medium text-emerald-800 dark:text-emerald-300">
                            {FIELD_LABELS[key] || key}
                          </p>
                          <p className="text-xs text-emerald-600/70 dark:text-emerald-400/70 truncate mt-0.5">
                            {(() => { const v = String(found[key] ?? ''); return v.slice(0, 50) + (v.length > 50 ? '…' : '') })()}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Missing fields */}
              {missing.length > 0 ? (
                <div className="card p-5">
                  <div className="flex items-center gap-2 mb-4">
                    <AlertTriangle size={16} className="text-amber-500" />
                    <h4 className="font-medium text-slate-800 dark:text-slate-200 text-sm">
                      Champs à compléter
                    </h4>
                    <Badge variant="amber">{missing.length}</Badge>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {missing.map(key => (
                      <div key={key} className="flex items-center gap-2 px-3 py-2.5 rounded-xl bg-amber-50 dark:bg-amber-900/10 border border-amber-100 dark:border-amber-800/30">
                        <AlertTriangle size={13} className="text-amber-500 flex-shrink-0" />
                        <p className="text-xs font-medium text-amber-800 dark:text-amber-300">
                          {FIELD_LABELS[key] || key}
                        </p>
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-3">
                    Ces champs seront à remplir dans le formulaire de paramétrage.
                  </p>
                </div>
              ) : (
                <div className="card p-5 border-emerald-100 dark:border-emerald-800/30 bg-emerald-50/50 dark:bg-emerald-900/10">
                  <div className="flex items-center gap-3">
                    <CheckCircle size={20} className="text-emerald-500" />
                    <div>
                      <p className="font-medium text-emerald-800 dark:text-emerald-200 text-sm">
                        Toutes les informations ont été détectées !
                      </p>
                      <p className="text-xs text-emerald-600/80 dark:text-emerald-400/80 mt-0.5">
                        Votre document contient suffisamment d'informations pour la couverture.
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="card p-10 text-center">
              <p className="text-slate-500 dark:text-slate-400 text-sm">
                {error || 'Lancez la détection pour identifier les champs manquants'}
              </p>
              <Button variant="primary" size="sm" onClick={handleDetect} className="mt-3 mx-auto" loading={loading}>
                Détecter
              </Button>
            </div>
          )}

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
            <div className="flex flex-col gap-3">
              <Button variant="outline" size="md" onClick={handleDetect} loading={loading}
                leftIcon={<Search size={15} />} className="w-full justify-center">
                Relancer la détection
              </Button>
              <Button variant="primary" size="md" onClick={handleContinue} disabled={!result}
                rightIcon={<ArrowRight size={15} />} className="w-full justify-center">
                Paramétrage
              </Button>
            </div>
          </div>

          {result && (
            <div className="card p-5">
              <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-3">Résumé</h4>
              <div className="flex flex-col gap-2">
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500 dark:text-slate-400">Détectés</span>
                  <span className="font-medium text-emerald-600 dark:text-emerald-400">{foundKeys.length}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500 dark:text-slate-400">Manquants</span>
                  <span className="font-medium text-amber-600 dark:text-amber-400">{missing.length}</span>
                </div>
                <div className="h-px bg-slate-100 dark:bg-slate-700 my-1" />
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500 dark:text-slate-400">Total</span>
                  <span className="font-medium text-slate-700 dark:text-slate-300">{foundKeys.length + missing.length}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  )
}
