import { useNavigate } from 'react-router-dom'
import { FileText, Trash2, Plus, Clock, Layers, RotateCcw } from 'lucide-react'
import { PageContainer } from '../components/layout/PageContainer'
import { PageHeader } from '../components/layout/PageContainer'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { EmptyState } from '../components/ui/EmptyState'
import { useLocalStorage } from '../hooks/useLocalStorage'

const DOC_TYPE_COLORS = {
  memoire: 'indigo', rapport_stage: 'blue', rapport_projet: 'purple',
  expose: 'green', demande: 'amber',
}

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire', rapport_stage: 'Rapport de stage',
  rapport_projet: 'Rapport de projet', expose: 'Exposé académique', demande: 'Demande',
}

function formatDate(iso) {
  try {
    return new Intl.DateTimeFormat('fr-FR', {
      day: '2-digit', month: 'short', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    }).format(new Date(iso))
  } catch {
    return iso
  }
}

export function Documents() {
  const navigate = useNavigate()
  const [docs, setDocs] = useLocalStorage('smartformat-docs', [])

  const removeDoc = (index) => {
    setDocs(prev => prev.filter((_, i) => i !== index))
  }

  const clearAll = () => {
    if (window.confirm('Vider tout l\'historique ?')) setDocs([])
  }

  const typeStats = docs.reduce((acc, doc) => {
    acc[doc.documentType] = (acc[doc.documentType] || 0) + 1
    return acc
  }, {})

  return (
    <PageContainer maxWidth="max-w-4xl">
      <PageHeader
        title="Mes documents"
        subtitle={`${docs.length} document${docs.length > 1 ? 's' : ''} généré${docs.length > 1 ? 's' : ''}`}
        action={
          <div className="flex items-center gap-2">
            {docs.length > 0 && (
              <Button variant="ghost" size="sm" onClick={clearAll} leftIcon={<Trash2 size={14} />}>
                Vider
              </Button>
            )}
            <Button variant="primary" size="sm" onClick={() => navigate('/upload')} leftIcon={<Plus size={15} />}>
              Nouveau
            </Button>
          </div>
        }
      />

      {/* Stats bar */}
      {docs.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
          {Object.entries(typeStats).map(([type, count]) => (
            <div key={type} className="card p-3 flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-900/20 flex items-center justify-center flex-shrink-0">
                <FileText size={14} className="text-indigo-500" />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-700 text-slate-800 dark:text-slate-200">{count}</p>
                <p className="text-[10px] text-slate-400 truncate">{DOC_TYPE_NAMES[type] || type}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {docs.length === 0 ? (
        <EmptyState
          icon={<FileText size={28} />}
          title="Aucun document généré"
          description="Commencez par uploader un document pour le formater avec l'IA."
          action={
            <Button variant="primary" onClick={() => navigate('/upload')} leftIcon={<Plus size={16} />}>
              Créer mon premier document
            </Button>
          }
        />
      ) : (
        <div className="flex flex-col gap-3">
          {docs.map((doc, i) => (
            <div
              key={i}
              className="card-hover p-5 flex items-center gap-4 group animate-fade-up"
              style={{ animationDelay: `${i * 40}ms` }}
            >
              <div className="w-12 h-12 rounded-xl bg-indigo-50 dark:bg-indigo-900/20 flex items-center justify-center flex-shrink-0">
                <FileText size={20} className="text-indigo-500" />
              </div>

              <div className="flex-1 min-w-0">
                <p className="font-medium text-slate-800 dark:text-slate-200 text-sm truncate">
                  {doc.filename}
                </p>
                <div className="flex items-center gap-2 mt-1 flex-wrap">
                  <Badge variant={DOC_TYPE_COLORS[doc.documentType] || 'default'} className="text-[10px]">
                    {DOC_TYPE_NAMES[doc.documentType] || doc.documentType}
                  </Badge>
                  {doc.sectionsCount && (
                    <span className="text-xs text-slate-400 flex items-center gap-1">
                      <Layers size={10} /> {doc.sectionsCount} sections
                    </span>
                  )}
                  <span className="text-xs text-slate-400 flex items-center gap-1">
                    <Clock size={10} /> {formatDate(doc.date)}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0">
                <button
                  onClick={() => removeDoc(i)}
                  className="p-2 rounded-lg text-slate-300 hover:text-red-500 dark:text-slate-600 dark:hover:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 transition-all"
                  title="Supprimer"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </PageContainer>
  )
}
