import { useEffect, useMemo, useState } from 'react'
import { Camera, Eye, EyeOff, KeyRound, Mail, Moon, Save, Sun, Trash2, Upload, UserRound } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useTheme } from '../context/ThemeContext'
import { useAuth } from '../context/AuthContext'
import { changeProfilePassword, deleteProfileAvatar, getProfile, normalizeProfilePayload, pickAvatarPath, resolveMediaUrl, updateProfile, uploadProfileAvatar } from '../services/api'
import { useToast } from '../components/ui/Toast'

const emptyProfile = {
  full_name: '',
  email: '',
  avatar_url: '',
}

export function SettingsPage() {
  const toast = useToast()
  const { isDark, toggleTheme } = useTheme()
  const { user, isAuthenticated, setCurrentUser, refreshUser } = useAuth()
  const [profile, setProfile] = useState(() => normalizeProfilePayload(user || {}, emptyProfile))
  const [loading, setLoading] = useState(false)
  const [avatarLoading, setAvatarLoading] = useState(false)
  const [avatarPreview, setAvatarPreview] = useState('')
  const [avatarError, setAvatarError] = useState(false)
  const [passwordLoading, setPasswordLoading] = useState(false)
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '', confirm_password: '' })
  const [visible, setVisible] = useState({ current: false, next: false, confirm: false })

  useEffect(() => {
    if (!isAuthenticated) return
    let mounted = true
    getProfile()
      .then(data => {
        if (!mounted) return
        const normalized = normalizeProfilePayload(data, emptyProfile)
        setProfile(normalized)
        setCurrentUser(normalized)
      })
      .catch(error => toast(error.message || 'Profil indisponible', 'warning'))
    return () => { mounted = false }
  }, [isAuthenticated, setCurrentUser])

  const avatarUrl = useMemo(() => avatarPreview || resolveMediaUrl(pickAvatarPath(profile), profile.avatar_cache_key || profile.updated_at || ''), [avatarPreview, profile.avatar_url, profile.avatar, profile.avatar_path, profile.profile_image_url, profile.photo_url, profile.image_url, profile.picture, profile.avatar_cache_key, profile.updated_at])
  const displayName = profile.full_name || profile.email || 'Utilisateur SmartFormat'

  useEffect(() => { setAvatarError(false) }, [avatarUrl])

  const update = (key, value) => setProfile(prev => ({ ...prev, [key]: value }))

  const saveProfile = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const payload = {
        full_name: profile.full_name,
        email: profile.email,
      }
      const updated = await updateProfile(payload)
      const normalized = normalizeProfilePayload(updated, { ...emptyProfile, ...profile })
      setProfile(normalized)
      setCurrentUser(normalized)
      toast('Profil mis à jour.', 'success')
    } catch (error) {
      toast(error.message || 'Mise à jour du profil impossible', 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleAvatar = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      toast('Format accepté : JPG, PNG ou WEBP.', 'warning')
      return
    }
    if (file.size > 3 * 1024 * 1024) {
      toast('La photo ne doit pas dépasser 3 Mo.', 'warning')
      return
    }
    const localPreview = URL.createObjectURL(file)
    setAvatarPreview(localPreview)
    setAvatarLoading(true)
    try {
      const updated = await uploadProfileAvatar(file)
      const cacheKey = Date.now()
      let nextProfile = normalizeProfilePayload(updated, { ...emptyProfile, ...profile })

      if (!pickAvatarPath(nextProfile)) {
        try {
          const freshProfile = await getProfile()
          nextProfile = normalizeProfilePayload(freshProfile, nextProfile)
        } catch {}
      }

      nextProfile.avatar_cache_key = cacheKey
      const serverAvatarUrl = resolveMediaUrl(pickAvatarPath(nextProfile), cacheKey)

      setProfile(nextProfile)
      setCurrentUser(nextProfile)
      setAvatarPreview(serverAvatarUrl || localPreview)
      if (serverAvatarUrl) URL.revokeObjectURL(localPreview)

      toast('Photo de profil mise à jour.', 'success')
    } catch (error) {
      setAvatarPreview('')
      URL.revokeObjectURL(localPreview)
      toast(error.message || 'Upload avatar impossible', 'error')
    } finally {
      setAvatarLoading(false)
      event.target.value = ''
    }
  }

  const removeAvatar = async () => {
    setAvatarLoading(true)
    try {
      const updated = await deleteProfileAvatar()
      setAvatarPreview('')
      const nextProfile = normalizeProfilePayload(updated, { ...emptyProfile, ...profile })
      nextProfile.avatar_url = ''
      nextProfile.avatar = ''
      nextProfile.avatar_path = ''
      nextProfile.avatarPath = ''
      nextProfile.photo_url = ''
      nextProfile.image_url = ''
      nextProfile.picture = ''
      nextProfile.avatar_cache_key = Date.now()
      setProfile(nextProfile)
      setCurrentUser(nextProfile)
      toast('Photo de profil supprimée.', 'success')
    } catch (error) {
      toast(error.message || 'Suppression avatar impossible', 'error')
    } finally {
      setAvatarLoading(false)
    }
  }

  const changePassword = async (e) => {
    e.preventDefault()
    if (passwords.new_password !== passwords.confirm_password) {
      toast('Les deux nouveaux mots de passe ne correspondent pas.', 'warning')
      return
    }
    if (passwords.new_password.length < 6) {
      toast('Le nouveau mot de passe doit contenir au moins 6 caractères.', 'warning')
      return
    }
    setPasswordLoading(true)
    try {
      await changeProfilePassword({
        current_password: passwords.current_password,
        new_password: passwords.new_password,
      })
      setPasswords({ current_password: '', new_password: '', confirm_password: '' })
      toast('Mot de passe mis à jour.', 'success')
      refreshUser().catch(() => null)
    } catch (error) {
      toast(error.message || 'Changement de mot de passe impossible', 'error')
    } finally {
      setPasswordLoading(false)
    }
  }

  return (
    <PageContainer>
      <PageHeader
        eyebrow="Profil"
        title="Profil et paramètres"
        subtitle="Gérez vos informations personnelles, votre photo, votre mot de passe et vos préférences visuelles."
      />

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[340px_minmax(0,1fr)]">
        <aside className="space-y-5">
          <div className="card p-5">
            <div className="flex flex-col items-center text-center">
              <div className="relative">
                <div className="grid h-28 w-28 place-items-center overflow-hidden rounded-[2rem] bg-gradient-to-br from-blue-600 to-sky-400 text-3xl font-black text-white shadow-xl shadow-blue-600/20">
                  {avatarUrl && !avatarError ? (
                    <img key={avatarUrl} src={avatarUrl} alt={displayName} className="h-full w-full object-cover" onError={() => setAvatarError(true)} />
                  ) : (
                    initials(displayName)
                  )}
                </div>
                <label className="absolute -bottom-2 -right-2 grid h-10 w-10 cursor-pointer place-items-center rounded-2xl bg-blue-600 text-white shadow-lg shadow-blue-600/25 transition hover:bg-blue-700">
                  <Camera size={16} />
                  <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleAvatar} className="hidden" />
                </label>
              </div>
              <h2 className="mt-5 text-lg font-black text-slate-950 dark:text-white">{displayName}</h2>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{profile.email}</p>
              <div className="mt-5 grid w-full grid-cols-2 gap-2">
                <label className="inline-flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white/70 px-3 py-2 text-xs font-black text-blue-600 transition hover:bg-blue-50 dark:border-blue-400/10 dark:bg-white/5 dark:text-blue-300 dark:hover:bg-white/10">
                  <Upload size={13} /> Changer
                  <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleAvatar} className="hidden" />
                </label>
                <Button type="button" variant="outline" size="sm" onClick={removeAvatar} loading={avatarLoading} leftIcon={<Trash2 size={13} />}>Retirer</Button>
              </div>
              <p className="mt-3 text-[11px] leading-5 text-slate-500 dark:text-slate-400">Formats : JPG, PNG, WEBP. Taille maximale : 3 Mo.</p>
            </div>
          </div>

          <div className="card p-5">
            <div className="mb-4 flex items-center justify-between gap-3">
              <div>
                <h3 className="font-black text-slate-900 dark:text-white">Apparence</h3>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Thème de l'interface.</p>
              </div>
              <Badge variant={isDark ? 'indigo' : 'blue'} dot>{isDark ? 'Sombre' : 'Clair'}</Badge>
            </div>
            <button onClick={toggleTheme} className="flex w-full items-center justify-between rounded-2xl border border-slate-200 bg-white/70 p-4 text-left transition hover:bg-blue-50 dark:border-blue-400/10 dark:bg-white/5 dark:hover:bg-white/10">
              <div className="flex items-center gap-3">
                <div className="grid h-11 w-11 place-items-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300">
                  {isDark ? <Moon size={20} /> : <Sun size={20} />}
                </div>
                <div>
                  <div className="text-sm font-black text-slate-900 dark:text-white">Changer le thème</div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">Basculer clair / sombre.</div>
                </div>
              </div>
              <span className="rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-black text-slate-700 dark:bg-white/10 dark:text-slate-100">Basculer</span>
            </button>
          </div>
        </aside>

        <div className="space-y-5">
          <form onSubmit={saveProfile} className="card p-5">
            <div className="mb-5">
              <h3 className="font-black text-slate-900 dark:text-white">Informations du profil</h3>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Ces données restent liées au compte connecté uniquement.</p>
            </div>

            <div className="grid grid-cols-1 gap-4">
              <Field label="Nom complet" icon={<UserRound size={14} />}>
                <input className="input-field" value={profile.full_name || ''} onChange={e => update('full_name', e.target.value)} required minLength={2} />
              </Field>
              <Field label="Email" icon={<Mail size={14} />}>
                <input className="input-field" type="email" value={profile.email || ''} onChange={e => update('email', e.target.value)} required />
              </Field>
            </div>

            <div className="mt-5 flex justify-end">
              <Button type="submit" variant="primary" loading={loading} leftIcon={<Save size={15} />}>Enregistrer le profil</Button>
            </div>
          </form>

          <form onSubmit={changePassword} className="card p-5">
            <div className="mb-5">
              <h3 className="font-black text-slate-900 dark:text-white">Mot de passe</h3>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Aucune suggestion forcée côté front. Vous choisissez votre mot de passe.</p>
            </div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <PasswordField label="Mot de passe actuel" value={passwords.current_password} visible={visible.current} onToggle={() => setVisible(v => ({ ...v, current: !v.current }))} onChange={value => setPasswords(p => ({ ...p, current_password: value }))} />
              <PasswordField label="Nouveau mot de passe" value={passwords.new_password} visible={visible.next} onToggle={() => setVisible(v => ({ ...v, next: !v.next }))} onChange={value => setPasswords(p => ({ ...p, new_password: value }))} />
              <PasswordField label="Confirmer" value={passwords.confirm_password} visible={visible.confirm} onToggle={() => setVisible(v => ({ ...v, confirm: !v.confirm }))} onChange={value => setPasswords(p => ({ ...p, confirm_password: value }))} />
            </div>
            <div className="mt-5 flex justify-end">
              <Button type="submit" variant="outline" loading={passwordLoading} leftIcon={<KeyRound size={15} />}>Mettre à jour le mot de passe</Button>
            </div>
          </form>
        </div>
      </div>
    </PageContainer>
  )
}

function initials(name = 'SF') {
  return String(name).split(/[\s@._-]+/).filter(Boolean).slice(0, 2).map(part => part[0]?.toUpperCase()).join('') || 'SF'
}

function Field({ label, icon, children }) {
  return (
    <label className="block">
      <span className="mb-2 flex items-center gap-2 text-xs font-black uppercase tracking-wide text-slate-500 dark:text-slate-400">
        {icon}{label}
      </span>
      {children}
    </label>
  )
}

function PasswordField({ label, value, onChange, visible, onToggle }) {
  return (
    <Field label={label} icon={<KeyRound size={14} />}>
      <div className="relative">
        <input
          className="input-field pr-11"
          type={visible ? 'text' : 'password'}
          value={value}
          onChange={e => onChange(e.target.value)}
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          minLength={label === 'Mot de passe actuel' ? 1 : 6}
          required
        />
        <button
          type="button"
          onClick={onToggle}
          className="absolute right-3 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-blue-700 dark:hover:bg-white/10 dark:hover:text-blue-200"
          aria-label={visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
        >
          {visible ? <EyeOff size={16} /> : <Eye size={16} />}
        </button>
      </div>
    </Field>
  )
}