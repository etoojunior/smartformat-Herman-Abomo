import { useEffect, useMemo, useState } from 'react'
import { Bell, CheckCheck, Clock3, Inbox, RefreshCw } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { listNotifications, markAllNotificationsRead, markNotificationRead } from '../services/api'
import { useToast } from '../components/ui/Toast'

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

function notifVariant(type) {
  if (type === 'success') return 'green'
  if (type === 'warning') return 'amber'
  if (type === 'error') return 'red'
  return 'blue'
}

export function NotificationsPage() {
  const toast = useToast()
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  const unreadCount = useMemo(() => notifications.filter(item => !item.is_read).length, [notifications])
  const filtered = useMemo(() => {
    if (filter === 'unread') return notifications.filter(item => !item.is_read)
    if (filter === 'read') return notifications.filter(item => item.is_read)
    return notifications
  }, [notifications, filter])

  const load = async () => {
    setLoading(true)
    try {
      const data = await listNotifications()
      setNotifications(Array.isArray(data) ? data : [])
    } catch (error) {
      toast(error.message || 'Chargement des notifications impossible', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const readOne = async (notification) => {
    if (!notification?.id || notification.is_read) return
    try {
      const updated = await markNotificationRead(notification.id)
      setNotifications(prev => prev.map(item => item.id === updated.id ? updated : item))
    } catch (error) {
      toast(error.message || 'Impossible de marquer la notification comme lue', 'warning')
    }
  }

  const readAll = async () => {
    try {
      await markAllNotificationsRead()
      setNotifications(prev => prev.map(item => ({ ...item, is_read: true, read_at: item.read_at || new Date().toISOString() })))
      toast('Toutes les notifications ont été marquées comme lues.', 'success')
    } catch (error) {
      toast(error.message || 'Action impossible', 'warning')
    }
  }

  return (
    <PageContainer>
      <PageHeader
        eyebrow="Centre de notifications"
        title="Notifications"
        subtitle="Toutes les alertes de votre compte SmartFormat, séparées des historiques administrateur."
        action={<Button variant="outline" size="sm" onClick={load} loading={loading} leftIcon={<RefreshCw size={13} />}>Actualiser</Button>}
      />

      <section className="mb-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Stat label="Total" value={notifications.length} icon={<Bell size={18} />} />
        <Stat label="Non lues" value={unreadCount} icon={<Inbox size={18} />} variant="amber" />
        <Stat label="Lues" value={notifications.length - unreadCount} icon={<CheckCheck size={18} />} variant="green" />
      </section>

      <div className="premium-card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 dark:border-white/5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-2">
            <FilterButton active={filter === 'all'} onClick={() => setFilter('all')}>Toutes</FilterButton>
            <FilterButton active={filter === 'unread'} onClick={() => setFilter('unread')}>Non lues</FilterButton>
            <FilterButton active={filter === 'read'} onClick={() => setFilter('read')}>Lues</FilterButton>
          </div>
          <Button variant="primary" size="sm" onClick={readAll} disabled={unreadCount === 0} leftIcon={<CheckCheck size={13} />}>Tout marquer comme lu</Button>
        </div>

        {loading ? (
          <div className="grid min-h-[260px] place-items-center p-8 text-center">
            <div>
              <div className="mx-auto mb-3 h-10 w-10 animate-pulse rounded-2xl bg-blue-100 dark:bg-blue-400/10" />
              <p className="text-sm font-black text-slate-700 dark:text-slate-200">Chargement des notifications...</p>
            </div>
          </div>
        ) : filtered.length === 0 ? (
          <div className="grid min-h-[260px] place-items-center p-8 text-center">
            <div>
              <Inbox size={34} className="mx-auto mb-3 text-slate-300 dark:text-slate-600" />
              <p className="text-sm font-black text-slate-700 dark:text-slate-200">Aucune notification à afficher.</p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Les prochaines générations et téléchargements apparaîtront ici.</p>
            </div>
          </div>
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-white/5">
            {filtered.map(notification => (
              <button
                key={notification.id}
                type="button"
                onClick={() => readOne(notification)}
                className={`block w-full p-4 text-left transition hover:bg-blue-50/60 dark:hover:bg-white/5 ${notification.is_read ? 'bg-transparent' : 'bg-blue-50/70 dark:bg-blue-500/10'}`}
              >
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={notifVariant(notification.type)}>{notification.type || 'info'}</Badge>
                      {!notification.is_read && <span className="h-2 w-2 rounded-full bg-blue-600 dark:bg-blue-300" />}
                      <h3 className="text-sm font-black text-slate-900 dark:text-white">{notification.title || 'Notification'}</h3>
                    </div>
                    <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{notification.message}</p>
                    {notification.action_type && <p className="mt-2 text-[11px] font-bold uppercase tracking-wide text-slate-400 dark:text-slate-500">{notification.action_type.replace(/_/g, ' ')}</p>}
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <Clock3 size={13} />
                    {fmtDate(notification.created_at)}
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </PageContainer>
  )
}

function FilterButton({ active, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-xl px-3 py-2 text-xs font-black transition ${active ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'bg-slate-100 text-slate-600 hover:bg-blue-50 hover:text-blue-700 dark:bg-white/10 dark:text-slate-300 dark:hover:bg-white/15 dark:hover:text-white'}`}
    >
      {children}
    </button>
  )
}

function Stat({ label, value, icon, variant = 'blue' }) {
  const colors = {
    blue: 'bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300',
    amber: 'bg-amber-50 text-amber-600 dark:bg-amber-400/10 dark:text-amber-300',
    green: 'bg-emerald-50 text-emerald-600 dark:bg-emerald-400/10 dark:text-emerald-300',
  }
  return (
    <div className="card p-4">
      <div className="mb-3 flex items-center justify-between">
        <div className={`grid h-11 w-11 place-items-center rounded-2xl ${colors[variant]}`}>{icon}</div>
      </div>
      <div className="text-3xl font-black tracking-tight text-slate-950 dark:text-white">{value}</div>
      <div className="mt-1 text-xs font-black text-slate-500 dark:text-slate-400">{label}</div>
    </div>
  )
}
