import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Info, Sparkles } from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { FileUploader } from '../components/workflow/FileUploader'
import { useWorkflow } from '../context/WorkflowContext'
import { uploadDocument } from '../services/api'
import { useToast } from '../components/ui/Toast'
import { Badge } from '../components/ui/Badge'

const SUPPORTED_FORMATS = [
  { label: 'PDF', desc: 'Documents PDF textuels' },
  { label: 'DOCX', desc: 'Microsoft Word' },
  { label: 'DOC', desc: 'Word ancien format' },
  { label: 'TXT', desc: 'Texte brut' },
]

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire',
  rapport_stage: 'Rapport de stage',
  rapport_projet: 'Rapport de projet',
  expose: 'Exposé académique',
  demande: 'Demande administrative',
}

export function Upload() {
  const navigate = useNavigate()
  const { setUpload, setStep } = useWorkflow()
  const toast = useToast()

  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  const handleUpload = async (file) => {
    setLoading(true)
    setError(null)
    setProgress(0)

    try {
      const data = await uploadDocument(file, setProgress)
      setResult(data)

      setUpload({
        file,
        text: data.raw_text || data.preview || '',
        documentType: data.document_type,
        textLength: data.text_length,
        preview: data.preview,
      })

      toast(`Document analysé : ${DOC_TYPE_NAMES[data.document_type] || data.document_type}`, 'success')

      // Short delay for UX then navigate
      setTimeout(() => {
        setStep(1)
        navigate('/analyze')
      }, 1200)
    } catch (err) {
      setError(err.message)
      toast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <PageContainer>
      <WorkflowStepper currentStep={0} />

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Main upload area */}
        <div className="lg:col-span-3">
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-1">
              <Sparkles size={18} className="text-indigo-500" />
              <h3 className="font-display font-600 text-slate-900 dark:text-white">
                Importer votre document
              </h3>
            </div>
            <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
              Uploadez votre document brut. L'IA détectera automatiquement le type et la structure.
            </p>

            <FileUploader
              onUpload={handleUpload}
              loading={loading}
              uploadProgress={progress}
              error={error}
            />

            {result && (
              <div className="mt-4 p-4 rounded-xl bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-200 dark:border-emerald-700/50 animate-fade-up">
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-lg bg-emerald-100 dark:bg-emerald-900/40 flex items-center justify-center flex-shrink-0">
                    <Sparkles size={14} className="text-emerald-600 dark:text-emerald-400" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-emerald-800 dark:text-emerald-200 text-sm">
                      Document analysé avec succès
                    </p>
                    <div className="flex flex-wrap gap-2 mt-2">
                      <Badge variant="green">
                        {DOC_TYPE_NAMES[result.document_type] || result.document_type}
                      </Badge>
                      <Badge variant="default">
                        {(result.text_length / 1000).toFixed(1)}k caractères
                      </Badge>
                    </div>
                    {result.preview && (
                      <p className="text-xs text-emerald-700 dark:text-emerald-300 mt-2 line-clamp-2 opacity-70">
                        {result.preview}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Sidebar info */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          <div className="card p-5">
            <div className="flex items-center gap-2 mb-3">
              <Info size={15} className="text-slate-400" />
              <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm">Formats supportés</h4>
            </div>
            <div className="flex flex-col gap-2">
              {SUPPORTED_FORMATS.map(({ label, desc }) => (
                <div key={label} className="flex items-center gap-2">
                  <Badge variant="indigo" className="text-[10px] font-mono w-12 justify-center flex-shrink-0">
                    {label}
                  </Badge>
                  <span className="text-xs text-slate-500 dark:text-slate-400">{desc}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="card p-5">
            <h4 className="font-medium text-slate-700 dark:text-slate-300 text-sm mb-3">
              Que fait l'IA ?
            </h4>
            <div className="flex flex-col gap-2.5">
              {[
                '🔍 Détecte automatiquement le type de document',
                '📐 Identifie les sections présentes',
                '✍️ Améliore le contenu académiquement',
                '📄 Génère un DOCX professionnel',
              ].map((item, i) => (
                <p key={i} className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                  {item}
                </p>
              ))}
            </div>
          </div>

          <div className="card p-5 border-indigo-100 dark:border-indigo-800/30 bg-indigo-50/50 dark:bg-indigo-900/10">
            <div className="flex items-center gap-2 mb-1">
              <Sparkles size={14} className="text-indigo-500" />
              <span className="text-xs font-medium text-indigo-700 dark:text-indigo-300">
                Propulsé par LLaMA 3.3 70B
              </span>
            </div>
            <p className="text-xs text-indigo-600/70 dark:text-indigo-400/70">
              Modèle de langage de pointe pour des résultats académiques de qualité professionnelle.
            </p>
          </div>
        </div>
      </div>
    </PageContainer>
  )
}
