import { useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowLeft, Bell, CheckCheck, ChevronDown, LogIn, LogOut, Menu, Settings, UserRound } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { listNotifications, markAllNotificationsRead, markNotificationRead, pickAvatarPath, resolveMediaUrl } from '../../services/api'
import { useToast } from '../ui/Toast'

const meta = {
  '/': { title: 'Accueil', sub: 'Présentation de SmartFormat.' },
  '/login': { title: 'Connexion', sub: 'Accédez à votre espace utilisateur.' },
  '/dashboard': { title: 'Dashboard', sub: 'Vue générale de vos documents et traitements.' },
  '/documents': { title: 'Mes documents', sub: 'Historique, aperçu final et re-téléchargement.' },
  '/notifications': { title: 'Notifications', sub: 'Alertes liées à votre compte.' },
  '/history': { title: 'Historique admin', sub: 'Journal global réservé aux administrateurs.' },
  '/analyze': { title: 'Analyse en cours', sub: 'Analyse non destructive du document.' },
  '/missing': { title: 'Informations manquantes', sub: 'Complétez seulement les informations nécessaires.' },
  '/configure': { title: 'Configuration', sub: 'Contrôlez les options avant génération.' },
  '/generate': { title: 'Génération du document', sub: 'Le backend applique la charte et produit le DOCX.' },
  '/result': { title: 'Résultat final', sub: 'Téléchargement et aperçu du document généré.' },
  '/settings': { title: 'Profil', sub: 'Profil utilisateur, photo, mot de passe et préférences.' },
}

function initials(nameOrEmail = 'SF') {
  return String(nameOrEmail)
    .split(/[\s@._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map(s => s[0]?.toUpperCase())
    .join('') || 'SF'
}

function fmtTime(iso) {
  try { return new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }).format(new Date(iso)) }
  catch { return '' }
}

export function TopBar({ onOpenMobile }) {
  const location = useLocation()
  const navigate = useNavigate()
  const toast = useToast()
  const { user, isAuthenticated, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [notifications, setNotifications] = useState([])
  const [loadingNotifications, setLoadingNotifications] = useState(false)
  const [avatarError, setAvatarError] = useState(false)
  const profileRef = useRef(null)
  const notifRef = useRef(null)
  const key = '/' + location.pathname.split('/')[1]
  const { title, sub } = meta[key] || { title: 'SmartFormat', sub: null }
  const canBack = !['/', '/dashboard', '/documents', '/settings', '/login', '/notifications', '/history'].includes(location.pathname)
  const unreadCount = useMemo(() => notifications.filter(n => !n.is_read).length, [notifications])
  const avatarUrl = useMemo(() => {
    if (!user) return null
    return resolveMediaUrl(pickAvatarPath(user), user?.avatar_cache_key || user?.id || 'default')
  }, [user?.avatar_cache_key, user?.id, user?.profile_picture])

  useEffect(() => { setAvatarError(false) }, [avatarUrl])

  // Fermer les menus au clic extérieur
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (profileRef.current && !profileRef.current.contains(e.target)) {
        setOpen(false)
      }
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const loadNotifications = async () => {
    if (!isAuthenticated) return
    setLoadingNotifications(true)
    try {
      const data = await listNotifications()
      setNotifications(Array.isArray(data) ? data : [])
    } catch (error) {
      toast(error.message || 'Notifications indisponibles', 'warning')
    } finally {
      setLoadingNotifications(false)
    }
  }

  useEffect(() => {
    if (!isAuthenticated) {
      setNotifications([])
      return
    }
    loadNotifications()
  }, [isAuthenticated])

  const handleReadOne = async (notification) => {
    if (!notification?.id) return
    try {
      const updated = await markNotificationRead(notification.id)
      setNotifications(prev => prev.map(n => n.id === updated.id ? updated : n))
    } catch (error) {
      toast(error.message || 'Lecture impossible', 'warning')
    }
  }

  const handleReadAll = async () => {
    try {
      await markAllNotificationsRead()
      setNotifications(prev => prev.map(n => ({ ...n, is_read: true, read_at: n.read_at || new Date().toISOString() })))
    } catch (error) {
      toast(error.message || 'Lecture globale impossible', 'warning')
    }
  }

  const handleLogout = () => {
    logout()
    setOpen(false)
    setNotifOpen(false)
    toast('Déconnexion réussie.', 'success')
    navigate('/')
  }

  const goProfile = () => {
    setOpen(false)
    navigate('/settings')
  }

  const goNotifications = () => {
    setNotifOpen(false)
    navigate('/notifications')
  }

  const toggleNotif = () => {
    setNotifOpen(v => !v)
    setOpen(false)
    if (!notifOpen) loadNotifications()
  }

  const toggleProfile = () => {
    setOpen(v => !v)
    setNotifOpen(false)
  }

  console.log("USER =", user);
  console.log("PATH =", pickAvatarPath(user));
  console.log("URL", avatarUrl);


  return (
    <header className="topbar-shell sticky top-0 z-30 flex min-h-16 items-center justify-between gap-3 px-4 py-3 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobile}
          className="grid h-9 w-9 shrink-0 place-items-center rounded-xl text-slate-500 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10 lg:hidden"
          aria-label="Ouvrir le menu"
        >
          <Menu size={18} />
        </button>
        {canBack && (
          <button
            type="button"
            onClick={() => navigate(-1)}
            className="hidden h-9 w-9 shrink-0 place-items-center rounded-xl text-slate-500 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10 sm:grid"
            aria-label="Retour"
          >
            <ArrowLeft size={16} />
          </button>
        )}
        <div className="min-w-0">
          <h1 className="truncate text-sm font-black leading-none text-slate-950 dark:text-white sm:text-base">{title}</h1>
          {sub && <p className="mt-1 hidden truncate text-xs text-slate-500 dark:text-slate-400 sm:block">{sub}</p>}
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        {isAuthenticated ? (
          <div className="relative" ref={notifRef}>
            <button
              type="button"
              onClick={toggleNotif}
              className="relative grid h-10 w-10 place-items-center rounded-2xl border border-slate-200 bg-white/80 text-slate-600 shadow-sm transition hover:bg-blue-50 hover:text-blue-700 dark:border-blue-400/10 dark:bg-white/5 dark:text-slate-300 dark:hover:bg-white/10"
              aria-label="Notifications"
            >
              <Bell size={17} />
              {unreadCount > 0 && <span className="absolute -right-1 -top-1 grid h-5 min-w-5 place-items-center rounded-full bg-red-500 px-1 text-[10px] font-black text-white">{unreadCount > 9 ? '9+' : unreadCount}</span>}
            </button>
            {notifOpen && (
              <div className="profile-menu w-[min(92vw,380px)] animate-fade-up">
                <div className="mb-2 flex items-center justify-between gap-3 px-2 pt-1">
                  <div>
                    <p className="text-xs font-black text-slate-900 dark:text-white">Notifications</p>
                    <p className="text-[10px] text-slate-500 dark:text-slate-400">{unreadCount} non lue(s)</p>
                  </div>
                  <button type="button" onClick={handleReadAll} className="inline-flex items-center gap-1 rounded-xl px-2 py-1 text-[11px] font-black text-blue-600 hover:bg-blue-50 dark:text-blue-300 dark:hover:bg-blue-500/10"><CheckCheck size={13} /> Tout lire</button>
                </div>
                <div className="max-h-[300px] overflow-y-auto pr-1">
                  {loadingNotifications && <div className="px-2 py-4 text-center text-xs text-slate-500 dark:text-slate-400">Chargement...</div>}
                  {!loadingNotifications && notifications.length === 0 && <div className="px-2 py-4 text-center text-xs text-slate-500 dark:text-slate-400">Aucune notification.</div>}
                  {!loadingNotifications && notifications.slice(0, 6).map(notification => (
                    <button
                      key={notification.id}
                      type="button"
                      onClick={() => handleReadOne(notification)}
                      className={`mb-1 w-full rounded-xl px-3 py-2 text-left transition ${notification.is_read ? 'hover:bg-slate-50 dark:hover:bg-white/5' : 'bg-blue-50 text-blue-900 hover:bg-blue-100 dark:bg-blue-500/10 dark:text-blue-100 dark:hover:bg-blue-500/15'}`}
                    >
                      <span className="block truncate text-xs font-black">{notification.title || 'Notification'}</span>
                      <span className="mt-1 block line-clamp-2 text-[11px] leading-4 text-slate-500 dark:text-slate-400">{notification.message}</span>
                      <span className="mt-1 block text-[10px] text-slate-400 dark:text-slate-500">{fmtTime(notification.created_at)}</span>
                    </button>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={goNotifications}
                  className="mt-2 w-full rounded-xl bg-slate-100 px-3 py-2 text-xs font-black text-blue-700 transition hover:bg-blue-50 dark:bg-white/10 dark:text-blue-200 dark:hover:bg-white/15"
                >
                  Voir toutes les notifications
                </button>
              </div>
            )}
          </div>
        ) : null}

        <div className="relative" ref={profileRef}>
          <button
            type="button"
            onClick={toggleProfile}
            className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white/85 px-2.5 py-2 text-slate-900 shadow-sm transition hover:bg-blue-50 dark:border-blue-400/10 dark:bg-white/5 dark:text-slate-100 dark:hover:bg-white/10"
          >
            <div className="grid h-8 w-8 overflow-hidden place-items-center rounded-full bg-gradient-to-br from-blue-600 to-sky-400 text-xs font-black text-white">
              {avatarUrl && !avatarError ? <img key={avatarUrl} src={avatarUrl} alt={user?.full_name || user?.email || 'Profil'} className="h-full w-full object-cover" onError={() => setAvatarError(true)} /> : initials(user?.full_name || user?.email || 'SF')}
            </div>
            <div className="hidden text-left sm:block">
              <div className="max-w-[130px] truncate text-xs font-black leading-none">{isAuthenticated ? user?.full_name || 'Utilisateur' : 'Invité'}</div>
              <div className="mt-1 max-w-[130px] truncate text-[10px] text-slate-500 dark:text-slate-400">{isAuthenticated ? user?.email || 'SmartFormat' : 'Connexion requise'}</div>
            </div>
            <ChevronDown size={14} />
          </button>
          {open && (
            <div className="profile-menu animate-fade-up">
              {isAuthenticated ? (
                <>
                  <button type="button" onClick={goProfile}><UserRound size={16} /> Mon profil</button>
                  <button type="button" onClick={goProfile}><Settings size={16} /> Paramètres</button>
                  <div className="my-1 border-t border-slate-200 dark:border-blue-400/10" />
                  <button type="button" onClick={handleLogout} className="text-red-500 dark:text-red-300"><LogOut size={16} /> Déconnexion</button>
                </>
              ) : (
                <button type="button" onClick={() => navigate('/login')}><LogIn size={16} /> Se connecter</button>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  )
}