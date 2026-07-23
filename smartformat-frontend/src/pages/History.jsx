import { useEffect, useMemo, useState } from 'react'
import { Activity, CalendarClock, FileText, RefreshCw, Search, ShieldCheck, UserRound } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { listAdminHistory } from '../services/api'
import { useToast } from '../components/ui/Toast'

const ACTION_LABELS = {
  document_generated: 'Document généré',
  document_downloaded: 'Document téléchargé',
  document_deleted: 'Document supprimé',
  profile_updated: 'Profil modifié',
  avatar_uploaded: 'Avatar ajouté',
  avatar_deleted: 'Avatar supprimé',
  password_changed: 'Mot de passe modifié',
}

function fmtDate(iso) {
  try {
    return new Intl.DateTimeFormat('fr-FR', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date(iso))
  } catch {
    return iso || ''
  }
}

function actionLabel(action) {
  return ACTION_LABELS[action] || String(action || 'activité').replace(/_/g, ' ')
}

export function HistoryPage() {
  const toast = useToast()
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const data = await listAdminHistory(250)
      setLogs(Array.isArray(data) ? data : [])
    } catch (error) {
      toast(error.message || 'Historique admin indisponible', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return logs
    return logs.filter(log => [
      log.user_full_name,
      log.user_email,
      log.action,
      log.target_type,
      log.target_id,
      log.details,
    ].some(value => String(value || '').toLowerCase().includes(q)))
  }, [logs, search])

  return (
    <PageContainer>
      <PageHeader
        eyebrow="Administration"
        title="Historique global"
        subtitle="Journal réservé aux administrateurs. Les utilisateurs simples ne voient pas cet écran."
        action={<Button variant="outline" size="sm" onClick={load} loading={loading} leftIcon={<RefreshCw size={13} />}>Actualiser</Button>}
      />

      <div className="mb-5 rounded-[1.75rem] border border-amber-200 bg-amber-50/70 p-4 dark:border-amber-400/20 dark:bg-amber-400/10">
        <div className="flex items-start gap-3">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-white text-amber-600 shadow-sm dark:bg-white/10 dark:text-amber-200">
            <ShieldCheck size={18} />
          </div>
          <div>
            <p className="text-sm font-black text-amber-800 dark:text-amber-100">Accès administrateur uniquement</p>
            <p className="mt-1 text-xs leading-5 text-amber-700/80 dark:text-amber-100/75">Cet historique mélange volontairement les actions de tous les comptes uniquement pour le rôle admin. Les utilisateurs simples sont exclus de cette page.</p>
          </div>
        </div>
      </div>

      <div className="premium-card mb-5 p-4">
        <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white/80 px-3 py-2 transition-colors duration-300 dark:border-slate-700 dark:bg-white/5">
          <Search size={15} className="text-slate-400" />
          <input
            type="text"
            placeholder="Rechercher par utilisateur, email, action, document..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="min-w-0 flex-1 bg-transparent text-sm text-slate-900 outline-none placeholder:text-slate-400 dark:text-white"
          />
        </div>
      </div>

      <div className="premium-card overflow-hidden">
        <div className="hidden grid-cols-[180px_1fr_150px_190px] bg-slate-50 px-5 py-3 text-[11px] font-black uppercase tracking-wider text-slate-400 dark:bg-white/5 dark:text-slate-500 xl:grid">
          <span>Utilisateur</span><span>Action</span><span>Cible</span><span>Date</span>
        </div>

        {loading ? (
          <div className="grid min-h-[260px] place-items-center p-8 text-center">
            <div>
              <div className="mx-auto mb-3 h-10 w-10 animate-pulse rounded-2xl bg-blue-100 dark:bg-blue-400/10" />
              <p className="text-sm font-black text-slate-700 dark:text-slate-200">Chargement de l’historique...</p>
            </div>
          </div>
        ) : filtered.length === 0 ? (
          <div className="grid min-h-[260px] place-items-center p-8 text-center">
            <div>
              <Activity size={34} className="mx-auto mb-3 text-slate-300 dark:text-slate-600" />
              <p className="text-sm font-black text-slate-700 dark:text-slate-200">Aucune activité trouvée.</p>
            </div>
          </div>
        ) : (
          <>
            <div className="hidden xl:block">
              {filtered.map(log => <HistoryRow key={log.id} log={log} />)}
            </div>
            <div className="space-y-3 p-4 xl:hidden">
              {filtered.map(log => <HistoryCard key={log.id} log={log} />)}
            </div>
          </>
        )}
      </div>
    </PageContainer>
  )
}

function HistoryRow({ log }) {
  return (
    <div className="grid grid-cols-[180px_1fr_150px_190px] items-center border-t border-slate-100 px-5 py-3.5 transition hover:bg-blue-50/60 dark:border-white/5 dark:hover:bg-white/5">
      <UserBlock log={log} />
      <ActionBlock log={log} />
      <TargetBlock log={log} />
      <DateBlock log={log} />
    </div>
  )
}

function HistoryCard({ log }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white/70 p-4 dark:border-slate-700 dark:bg-white/5">
      <div className="mb-3 flex items-start justify-between gap-3">
        <UserBlock log={log} />
        <Badge variant="indigo">{actionLabel(log.action)}</Badge>
      </div>
      <ActionBlock log={log} />
      <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-500 dark:text-slate-400">
        <TargetBlock log={log} />
        <DateBlock log={log} />
      </div>
    </div>
  )
}

function UserBlock({ log }) {
  return (
    <div className="flex min-w-0 items-center gap-3">
      <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/15 dark:text-blue-300"><UserRound size={15} /></div>
      <div className="min-w-0">
        <p className="truncate text-sm font-black text-slate-800 dark:text-slate-100">{log.user_full_name || `Utilisateur #${log.user_id || '—'}`}</p>
        <p className="truncate text-[10px] text-slate-400 dark:text-slate-500">{log.user_email || 'email indisponible'}</p>
      </div>
    </div>
  )
}

function ActionBlock({ log }) {
  return (
    <div className="min-w-0">
      <p className="text-sm font-black text-slate-900 dark:text-white">{actionLabel(log.action)}</p>
      {log.details && <p className="mt-1 line-clamp-2 text-xs text-slate-500 dark:text-slate-400">{log.details}</p>}
    </div>
  )
}

function TargetBlock({ log }) {
  return (
    <div className="inline-flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
      <FileText size={13} />
      <span>{log.target_type || '—'} {log.target_id ? `#${log.target_id}` : ''}</span>
    </div>
  )
}

function DateBlock({ log }) {
  return (
    <div className="inline-flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
      <CalendarClock size={13} />
      <span>{fmtDate(log.created_at)}</span>
    </div>
  )
}
