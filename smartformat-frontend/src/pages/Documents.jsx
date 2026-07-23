import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronDown, ChevronLeft, ChevronRight, Download, Eye, FileText, Plus, Search, Trash2 } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useLocalStorage } from '../hooks/useLocalStorage'
import { useToast } from '../components/ui/Toast'
import { useWorkflow } from '../context/WorkflowContext'
import { deleteDocumentBlob, downloadStoredDocument } from '../services/historyStore'
import { deleteServerDocument, downloadBlob, downloadServerDocument, listServerDocuments } from '../services/api'
import { formatDuration } from '../utils/documentData'
import { useAuth } from '../context/AuthContext'

const DOC_LABELS = { memoire: 'Mémoire', rapport_stage: 'Rapport de stage', rapport_projet: 'Rapport de projet', expose: 'Exposé', demande: 'Demande' }
function fmtDate(iso) { try { return new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(iso)) } catch { return iso } }
const PER_PAGE = 6

export function Documents() {
  const navigate = useNavigate()
  const toast = useToast()
  const { setResult, setStep } = useWorkflow()
  const { isAuthenticated } = useAuth()
  const [docs, setDocs] = useLocalStorage('smartformat-docs', [])
  const [serverDocs, setServerDocs] = useState([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('Tous')
  const [typeFilter, setTypeFilter] = useState('Tous')
  const [page, setPage] = useState(1)

  useEffect(() => {
    if (!isAuthenticated) return
    let mounted = true
    listServerDocuments()
      .then(data => { if (mounted) setServerDocs(Array.isArray(data) ? data : []) })
      .catch(error => toast(error.message || 'Historique backend indisponible', 'warning'))
    return () => { mounted = false }
  }, [isAuthenticated])

  const normalizedServerDocs = useMemo(() => serverDocs.map(doc => ({
    docId: `server_${doc.id}`,
    serverId: doc.id,
    filename: doc.generated_filename || doc.original_filename || `Document_${doc.id}.docx`,
    documentType: doc.doc_type,
    date: doc.created_at,
    status: doc.status === 'completed' ? 'Terminé' : doc.status,
    sectionsCount: null,
    hasBlob: true,
    source: 'backend',
    timings: doc.processing_time ? { generationSeconds: doc.processing_time } : {},
  })), [serverDocs])

  const allDocs = useMemo(() => {
    const serverIds = new Set(normalizedServerDocs.map(doc => String(doc.serverId)).filter(Boolean))
    const localOnly = docs.filter(Boolean).filter(doc => !doc.serverId || !serverIds.has(String(doc.serverId)))
    return [...normalizedServerDocs, ...localOnly]
  }, [normalizedServerDocs, docs])

  const filtered = allDocs.filter(doc => {
    const matchSearch = !search || doc.filename?.toLowerCase().includes(search.toLowerCase())
    const status = doc.status || 'Terminé'
    const matchStatus = statusFilter === 'Tous' || status === statusFilter
    const matchType = typeFilter === 'Tous' || doc.documentType === typeFilter
    return matchSearch && matchStatus && matchType
  })
  const totalPages = Math.max(1, Math.ceil(filtered.length / PER_PAGE))
  const paginated = filtered.slice((page - 1) * PER_PAGE, page * PER_PAGE)
  const pagesArr = Array.from({ length: Math.min(totalPages, 8) }, (_, i) => i + 1)

  const removeDoc = async (doc) => {
    if (doc.serverId) {
      try {
        await deleteServerDocument(doc.serverId)
        setServerDocs(prev => prev.filter(item => item.id !== doc.serverId))
        toast('Document supprimé de l’historique backend.', 'success')
      } catch (error) {
        toast(error.message || 'Suppression backend impossible', 'warning')
      }
      return
    }
    setDocs(prev => prev.filter(d => d.docId !== doc.docId && d.filename !== doc.filename))
    if (doc.docId) await deleteDocumentBlob(doc.docId)
  }

  const handleDownload = async (doc) => {
    if (doc.serverId) {
      try {
        const response = await downloadServerDocument(doc.serverId)
        downloadBlob(response.data, doc.filename || 'SmartFormat_document.docx')
      } catch (error) {
        toast(error.message || 'Téléchargement backend impossible', 'warning')
      }
      return
    }
    const ok = await downloadStoredDocument(doc)
    if (!ok) toast('Fichier local introuvable. Régénérez ce document pour le télécharger.', 'warning')
  }

  const handlePreview = (doc) => {
    setResult({ filename: doc.filename, documentType: doc.documentType, sectionsCount: doc.sectionsCount || 0, docId: doc.docId, serverId: doc.serverId, source: doc.source, hasBlob: doc.hasBlob, timings: doc.timings || {} })
    setStep(5)
    navigate('/result')
  }

  return (
    <PageContainer>
      <PageHeader eyebrow="Historique" title="Mes documents" subtitle="Retrouvez les vrais documents générés par SmartFormat, côté navigateur et côté backend." action={<Button variant="primary" size="sm" onClick={() => navigate('/upload')} leftIcon={<Plus size={13} />}>Nouveau document</Button>} />

      <div className="premium-card mb-5 p-4">
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-[1fr_170px_155px]">
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white/80 px-3 py-2 transition-colors duration-300 dark:border-slate-700 dark:bg-white/5">
            <Search size={15} className="text-slate-400" />
            <input type="text" placeholder="Rechercher un document..." value={search} onChange={e => setSearch(e.target.value)} className="min-w-0 flex-1 bg-transparent text-sm text-slate-900 outline-none placeholder:text-slate-400 dark:text-white" />
          </div>
          <SelectBox value={typeFilter} onChange={setTypeFilter} options={[[ 'Tous', 'Tous les types' ], ...Object.entries(DOC_LABELS)]} />
          <SelectBox value={statusFilter} onChange={setStatusFilter} options={[[ 'Tous', 'Tous les statuts' ], [ 'Terminé', 'Terminé' ], [ 'Erreur', 'Erreur' ], [ 'processing', 'En cours' ]]} />
        </div>
      </div>

      <div className="premium-card overflow-hidden">
        <div className="hidden grid-cols-[1fr_150px_170px_115px_190px] bg-slate-50 px-5 py-3 text-[11px] font-black uppercase tracking-wider text-slate-400 dark:bg-white/5 dark:text-slate-500 xl:grid">
          <span>Document</span><span>Type</span><span>Date et heure</span><span>Statut</span><span>Actions</span>
        </div>
        <div className="hidden xl:block">
          {paginated.map((doc, i) => <DocumentRow key={`${doc.docId || doc.filename}-${i}`} doc={doc} onPreview={handlePreview} onDownload={handleDownload} onDelete={removeDoc} />)}
        </div>
        <div className="space-y-3 p-4 xl:hidden">
          {paginated.map((doc, i) => <DocumentMobile key={`${doc.docId || doc.filename}-${i}`} doc={doc} onPreview={handlePreview} onDownload={handleDownload} onDelete={removeDoc} />)}
        </div>
        {paginated.length === 0 && (
          <div className="py-12 text-center">
            <FileText size={30} className="mx-auto mb-3 text-slate-300 dark:text-slate-600" />
            <p className="mx-auto mb-3 max-w-md text-sm text-slate-500 dark:text-slate-400">Aucun vrai document généré pour le moment. L’historique affiche uniquement les fichiers locaux ou backend réellement disponibles.</p>
            <Button variant="primary" size="sm" onClick={() => navigate('/upload')} leftIcon={<Plus size={13} />}>Créer un document</Button>
          </div>
        )}
      </div>

      {totalPages > 1 && (
        <div className="mt-5 flex items-center justify-center gap-1">
          <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="rounded-lg p-2 text-slate-500 disabled:text-slate-300 dark:text-slate-400 dark:disabled:text-slate-700"><ChevronLeft size={15} /></button>
          {pagesArr.map(n => <button key={n} onClick={() => setPage(n)} className={`h-8 w-8 rounded-lg text-xs font-black ${page === n ? 'bg-blue-600 text-white' : 'text-slate-500 hover:bg-blue-50 dark:text-slate-400 dark:hover:bg-white/10'}`}>{n}</button>)}
          <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="rounded-lg p-2 text-slate-500 disabled:text-slate-300 dark:text-slate-400 dark:disabled:text-slate-700"><ChevronRight size={15} /></button>
        </div>
      )}
    </PageContainer>
  )
}

function SelectBox({ value, onChange, options }) {
  return <div className="relative"><select value={value} onChange={e => onChange(e.target.value)} className="select-field text-sm">{options.map(([v, label]) => <option key={v} value={v}>{label}</option>)}</select><ChevronDown size={13} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400" /></div>
}

function statusVariant(status) { return (status || 'Terminé') === 'Erreur' ? 'red' : (status || 'Terminé') === 'processing' ? 'amber' : 'green' }
function statusLabel(status) { return (status || 'Terminé') === 'Erreur' ? 'Erreur' : (status || 'Terminé') === 'processing' ? 'En cours' : 'Terminé' }

function DocumentRow({ doc, onPreview, onDownload, onDelete }) {
  return <div className="grid grid-cols-[1fr_150px_170px_115px_190px] items-center border-t border-slate-100 px-5 py-3.5 transition hover:bg-blue-50/60 dark:border-white/5 dark:hover:bg-white/5">
    <DocIdentity doc={doc} />
    <div><Badge variant="indigo" className="text-[10px]">{DOC_LABELS[doc.documentType] || doc.documentType || 'Document'}</Badge></div>
    <span className="text-xs text-slate-500 dark:text-slate-400">{fmtDate(doc.date)}</span>
    <div><Badge variant={statusVariant(doc.status)} className="text-[10px]">{statusLabel(doc.status)}</Badge></div>
    <DocActions doc={doc} onPreview={onPreview} onDownload={onDownload} onDelete={onDelete} />
  </div>
}

function DocumentMobile({ doc, onPreview, onDownload, onDelete }) {
  return <div className="rounded-2xl border border-slate-200 bg-white/70 p-4 transition-colors duration-300 dark:border-slate-700 dark:bg-white/5">
    <DocIdentity doc={doc} />
    <div className="mt-3 flex flex-wrap gap-2"><Badge variant="indigo">{DOC_LABELS[doc.documentType] || 'Document'}</Badge><Badge variant={statusVariant(doc.status)}>{statusLabel(doc.status)}</Badge></div>
    <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">{fmtDate(doc.date)}</p>
    <div className="mt-4"><DocActions doc={doc} onPreview={onPreview} onDownload={onDownload} onDelete={onDelete} mobile /></div>
  </div>
}

function DocIdentity({ doc }) {
  return <div className="flex min-w-0 items-center gap-3"><div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/15 dark:text-blue-300"><FileText size={15} /></div><div className="min-w-0"><span className="block truncate text-sm font-black text-slate-800 dark:text-slate-100">{doc.filename}</span><span className="text-[10px] text-slate-400 dark:text-slate-500">{doc.source === 'backend' ? 'Historique backend' : doc.hasBlob ? 'Fichier local disponible' : 'Référence historique'}{doc.timings?.totalSeconds ? ` · ${formatDuration(doc.timings.totalSeconds)}` : ''}</span></div></div>
}

function DocActions({ doc, onPreview, onDownload, onDelete, mobile = false }) {
  return <div className={`flex items-center gap-1.5 ${mobile ? 'grid grid-cols-3' : ''}`}>
    <button onClick={() => onPreview(doc)} className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-blue-200 px-3 py-2 text-xs font-black text-blue-600 hover:bg-blue-50 dark:border-blue-500/25 dark:text-blue-300 dark:hover:bg-blue-500/10"><Eye size={13} /> Aperçu</button>
    <button onClick={() => onDownload(doc)} className="rounded-xl p-2 text-blue-600 hover:bg-blue-50 dark:text-blue-300 dark:hover:bg-blue-500/10" title="Télécharger"><Download size={15} /></button>
    <button onClick={() => onDelete(doc)} className="rounded-xl p-2 text-slate-400 hover:bg-red-50 hover:text-red-500 dark:hover:bg-red-500/10" title="Supprimer"><Trash2 size={15} /></button>
  </div>
}
