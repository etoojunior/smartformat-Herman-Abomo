import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, CheckCircle, Clock3, Download, Eye, FileText, Plus, TrendingUp } from 'lucide-react'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { useLocalStorage } from '../hooks/useLocalStorage'
import { downloadStoredDocument } from '../services/historyStore'
import { downloadBlob, downloadServerDocument, listServerDocuments } from '../services/api'
import { useToast } from '../components/ui/Toast'
import { useAuth } from '../context/AuthContext'

const DOC_TYPE_NAMES = {
  memoire: 'Mémoire', rapport_stage: 'Rapport de stage', rapport_projet: 'Rapport de projet', expose: 'Exposé', demande: 'Demande',
}

function fmt(iso) {
  try { return new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(iso)) }
  catch { return iso }
}

export function Dashboard() {
  const navigate = useNavigate()
  const toast = useToast()
  const { isAuthenticated, user } = useAuth()
  const [docs] = useLocalStorage('smartformat-docs', [])
  const [serverDocs, setServerDocs] = useState([])
  const displayName = user?.full_name || user?.name || user?.email || 'utilisateur'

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
    hasBlob: true,
    source: 'backend',
    timings: doc.processing_time ? { generationSeconds: doc.processing_time } : {},
  })), [serverDocs])

  const realDocs = useMemo(() => {
    const serverIds = new Set(normalizedServerDocs.map(doc => String(doc.serverId)).filter(Boolean))
    const localOnly = docs.filter(Boolean).filter(doc => !doc.serverId || !serverIds.has(String(doc.serverId)))
    return [...normalizedServerDocs, ...localOnly]
  }, [normalizedServerDocs, docs])
  const total = realDocs.length
  const termines = realDocs.filter(d => d.status !== 'processing').length
  const enCours = realDocs.filter(d => d.status === 'processing').length
  const displayDocs = realDocs.slice(0, 4)
  const typeCount = new Set(realDocs.map(d => d.documentType).filter(Boolean)).size

  const stats = [
    { value: total, label: 'Documents traités', icon: FileText, variant: 'blue' },
    { value: termines, label: 'Terminés', icon: CheckCircle, variant: 'green' },
    { value: enCours, label: 'En cours', icon: Clock3, variant: 'amber' },
    { value: typeCount, label: 'Types utilisés', icon: TrendingUp, variant: 'purple' },
  ]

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
    if (!ok) toast('Le fichier n’est pas disponible dans cet historique local.', 'warning')
  }

  return (
    <PageContainer>
      <PageHeader
        eyebrow="Espace utilisateur"
        title="Dashboard"
        subtitle="Suivez les documents récents, relancez un traitement et retrouvez rapidement vos exports."
        action={<Button variant="primary" onClick={() => navigate('/upload')} leftIcon={<Plus size={15} />}>Nouveau document</Button>}
      />

      <section className="mb-5 rounded-[1.75rem] border border-blue-100 bg-white/70 p-5 shadow-sm dark:border-blue-400/10 dark:bg-white/5 sm:p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <Badge variant="blue" dot>SmartFormat</Badge>
            <h2 className="mt-3 text-2xl font-black tracking-tight text-slate-950 dark:text-white sm:text-3xl">Bienvenue, {displayName}</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500 dark:text-slate-400">Votre espace SmartFormat est prêt : importer, analyser, compléter, configurer puis télécharger vos documents.</p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button variant="primary" onClick={() => navigate('/upload')} leftIcon={<Plus size={15} />}>Commencer</Button>
            <Button variant="outline" onClick={() => navigate('/documents')} rightIcon={<ArrowRight size={14} />}>Voir mes documents</Button>
          </div>
        </div>
      </section>

      <section className="mb-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map(({ value, label, icon: Icon, variant }, i) => (
          <div key={label} className="card p-4 animate-fade-up" style={{ animationDelay: `${i * 60}ms` }}>
            <div className="mb-3 flex items-center justify-between">
              <div className={`grid h-11 w-11 place-items-center rounded-2xl ${variant === 'green' ? 'bg-emerald-50 text-emerald-600 dark:bg-emerald-400/10 dark:text-emerald-300' : variant === 'amber' ? 'bg-amber-50 text-amber-600 dark:bg-amber-400/10 dark:text-amber-300' : variant === 'purple' ? 'bg-purple-50 text-purple-600 dark:bg-purple-400/10 dark:text-purple-300' : 'bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300'}`}>
                <Icon size={19} />
              </div>
              <Badge variant={variant === 'purple' ? 'purple' : variant} className="text-[10px]">Actif</Badge>
            </div>
            <div className="text-3xl font-black tracking-tight text-slate-950 dark:text-white">{value}</div>
            <div className="mt-1 text-xs font-black text-slate-500 dark:text-slate-400">{label}</div>
          </div>
        ))}
      </section>

      <section className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <div className="premium-card p-4 sm:p-5 xl:col-span-2">
          <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="font-black text-slate-900 dark:text-white">Documents récents</h3>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Historique local et backend, date de formatage et re-téléchargement.</p>
            </div>
            <button onClick={() => navigate('/documents')} className="flex items-center gap-1 text-xs font-black text-blue-600 dark:text-blue-300">Voir tout <ArrowRight size={12} /></button>
          </div>

          {displayDocs.length > 0 ? (
            <>
              <div className="hidden overflow-hidden rounded-2xl border border-slate-100 dark:border-white/5 lg:block">
                <div className="grid bg-slate-50 px-4 py-3 text-[11px] font-black uppercase tracking-wider text-slate-400 dark:bg-white/5 dark:text-slate-500" style={{ gridTemplateColumns: '1fr 130px 165px 90px 120px' }}>
                  <span>Document</span><span>Type</span><span>Date</span><span>Statut</span><span>Actions</span>
                </div>
                {displayDocs.map((doc, i) => <DocumentRow key={`${doc.filename}-${i}`} doc={doc} navigate={navigate} onDownload={handleDownload} />)}
              </div>

              <div className="space-y-3 lg:hidden">
                {displayDocs.map((doc, i) => <DocumentCard key={`${doc.filename}-${i}`} doc={doc} navigate={navigate} onDownload={handleDownload} />)}
              </div>
            </>
          ) : (
            <div className="rounded-2xl border border-dashed border-slate-200 bg-slate-50/70 p-7 text-center dark:border-slate-700 dark:bg-white/5">
              <FileText size={28} className="mx-auto mb-3 text-slate-300 dark:text-slate-600" />
              <p className="text-sm font-black text-slate-700 dark:text-slate-200">Aucun document généré pour le moment.</p>
              <p className="mx-auto mt-1 max-w-md text-xs leading-5 text-slate-500 dark:text-slate-400">Les exemples fictifs ont été retirés : l’historique affiche uniquement les vrais fichiers locaux ou backend.</p>
              <Button variant="primary" size="sm" className="mt-4" onClick={() => navigate('/upload')} leftIcon={<Plus size={13} />}>Créer un document</Button>
            </div>
          )}
        </div>

        <div className="premium-card p-5">
          <h3 className="font-black text-slate-900 dark:text-white">Parcours SmartFormat</h3>
          <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">Le frontend garde la logique existante : upload, analyse, formulaire si nécessaire, génération, résultat final.</p>
          <div className="mt-5 space-y-3">
            {['Importer le fichier', 'Analyser sans casser', 'Compléter les infos manquantes', 'Télécharger le rendu'].map((label, i) => (
              <div key={label} className="flex items-center gap-3 rounded-2xl bg-slate-50 p-3 dark:bg-white/5">
                <div className="grid h-8 w-8 place-items-center rounded-xl bg-blue-600 text-xs font-black text-white">{i + 1}</div>
                <span className="text-sm font-bold text-slate-700 dark:text-slate-200">{label}</span>
              </div>
            ))}
          </div>
          <Button variant="primary" size="md" className="mt-5 w-full" onClick={() => navigate('/upload')} leftIcon={<Plus size={14} />}>Lancer un traitement</Button>
        </div>
      </section>
    </PageContainer>
  )
}

function DocumentRow({ doc, navigate, onDownload }) {
  return (
    <div className="grid items-center border-t border-slate-100 px-4 py-3 transition hover:bg-blue-50/60 dark:border-white/5 dark:hover:bg-white/5" style={{ gridTemplateColumns: '1fr 130px 165px 90px 120px' }}>
      <div className="flex min-w-0 items-center gap-3">
        <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/15 dark:text-blue-300"><FileText size={15} /></div>
        <span className="truncate text-sm font-bold text-slate-800 dark:text-slate-100">{doc.filename}</span>
      </div>
      <span className="text-xs text-slate-500 dark:text-slate-400">{DOC_TYPE_NAMES[doc.documentType] || doc.documentType || 'Document'}</span>
      <span className="text-xs text-slate-500 dark:text-slate-400">{fmt(doc.date)}</span>
      <Badge variant="green" className="text-[10px]">Terminé</Badge>
      <div className="flex items-center gap-1.5">
        <button onClick={() => navigate('/result')} className="rounded-xl p-2 text-blue-600 hover:bg-blue-100 dark:text-blue-300 dark:hover:bg-blue-500/15" title="Aperçu final"><Eye size={14} /></button>
        <button onClick={() => onDownload(doc)} className="rounded-xl p-2 text-blue-600 hover:bg-blue-100 dark:text-blue-300 dark:hover:bg-blue-500/15" title="Télécharger"><Download size={14} /></button>
      </div>
    </div>
  )
}

function DocumentCard({ doc, navigate, onDownload }) {
  return (
    <div className="rounded-2xl border border-slate-100 bg-white/70 p-4 dark:border-white/5 dark:bg-white/5">
      <div className="flex items-start gap-3">
        <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/15 dark:text-blue-300"><FileText size={16} /></div>
        <div className="min-w-0 flex-1">
          <h4 className="truncate text-sm font-black text-slate-900 dark:text-white">{doc.filename}</h4>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{fmt(doc.date)}</p>
          <div className="mt-3 flex flex-wrap gap-2"><Badge variant="indigo">{DOC_TYPE_NAMES[doc.documentType] || 'Document'}</Badge><Badge variant="green">Terminé</Badge></div>
        </div>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-2">
        <Button variant="outline" size="sm" onClick={() => navigate('/result')} leftIcon={<Eye size={13} />}>Aperçu</Button>
        <Button variant="outline" size="sm" onClick={() => onDownload(doc)} leftIcon={<Download size={13} />}>Télécharger</Button>
      </div>
    </div>
  )
}
