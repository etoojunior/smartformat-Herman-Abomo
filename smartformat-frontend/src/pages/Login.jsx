import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, EyeOff, FileText, LockKeyhole, Mail, Moon, ShieldCheck, Sparkles, Sun, UserRound } from 'lucide-react'
import { Button } from '../components/ui/Button'
import { useToast } from '../components/ui/Toast'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const toast = useToast()
  const { isAuthenticated, login, register } = useAuth()
  const { isDark, toggleTheme } = useTheme()
  const [mode, setMode] = useState('login')
  const [loading, setLoading] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [form, setForm] = useState({ full_name: '', email: '', password: '', confirmPassword: '' })
  const from = location.state?.from?.pathname || '/dashboard'

  useEffect(() => {
    if (isAuthenticated) navigate(from, { replace: true })
  }, [isAuthenticated, navigate, from])

  const update = (key, value) => setForm(prev => ({ ...prev, [key]: value }))

  const switchMode = (nextMode) => {
    setMode(nextMode)
    setShowPassword(false)
    setShowConfirmPassword(false)
  }

  const submit = async (e) => {
    e.preventDefault()

    if (mode === 'register' && form.password !== form.confirmPassword) {
      toast('Les deux mots de passe ne correspondent pas.', 'warning')
      return
    }

    setLoading(true)
    try {
      const user = mode === 'register'
        ? await register({ full_name: form.full_name, email: form.email, password: form.password })
        : await login({ email: form.email, password: form.password })

      const welcomeName = user?.full_name || user?.name || user?.email || 'utilisateur'
      toast(mode === 'register' ? `Bienvenue ${welcomeName}, votre compte est prêt.` : `Bienvenue ${welcomeName}.`, 'success')
      navigate(from, { replace: true })
    } catch (error) {
      toast(error.message || 'Authentification impossible', 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-screen min-h-screen overflow-hidden bg-slate-50 text-slate-950 transition-colors duration-300 dark:bg-slate-950 dark:text-white">
      <div className="auth-aurora" aria-hidden="true" />
      <div className="auth-grid" aria-hidden="true" />

      <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-3 rounded-2xl bg-white/70 px-3 py-2 shadow-sm ring-1 ring-slate-200/80 backdrop-blur-xl transition hover:bg-white dark:bg-white/5 dark:ring-blue-400/10 dark:hover:bg-white/10">
          <div className="grid h-10 w-10 place-items-center rounded-2xl bg-gradient-to-br from-blue-600 to-sky-400 text-white shadow-lg shadow-blue-600/20">
            <FileText size={18} />
          </div>
          <span className="font-black tracking-tight text-slate-950 dark:text-white">
            Smart<span className="text-blue-600 dark:text-sky-300">Format</span>
          </span>
        </Link>

        <button
          type="button"
          onClick={toggleTheme}
          className="grid h-11 w-11 place-items-center rounded-2xl border border-slate-200 bg-white/75 text-slate-600 shadow-sm backdrop-blur-xl transition hover:bg-blue-50 hover:text-blue-700 dark:border-blue-400/10 dark:bg-white/5 dark:text-slate-300 dark:hover:bg-white/10"
          aria-label={isDark ? 'Activer le mode clair' : 'Activer le mode sombre'}
        >
          {isDark ? <Sun size={18} className="text-amber-300" /> : <Moon size={18} />}
        </button>
      </header>

      <section className="relative z-10 mx-auto grid min-h-[calc(100vh-76px)] w-full max-w-6xl place-items-center px-4 pb-8 sm:px-6 lg:px-8">
        <div className="auth-panel w-full max-w-[460px] animate-fade-up">
          <div className="mb-6 text-center">
            <div className="mx-auto mb-4 inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50/90 px-3 py-2 text-xs font-black text-blue-700 shadow-sm dark:border-blue-400/20 dark:bg-blue-500/10 dark:text-blue-200">
              <ShieldCheck size={14} /> Espace sécurisé
            </div>
            <h1 className="text-3xl font-black tracking-tight text-slate-950 dark:text-white sm:text-4xl">
              {mode === 'login' ? 'Connexion' : 'Créer un compte'}
            </h1>
            <p className="mx-auto mt-3 max-w-sm text-sm leading-6 text-slate-500 dark:text-slate-400">
              {mode === 'login'
                ? 'Connectez-vous pour retrouver vos documents, vos notifications et votre historique SmartFormat.'
                : 'Créez votre accès pour générer, suivre et télécharger vos documents en toute sécurité.'}
            </p>
          </div>

          <div className="mb-5 grid grid-cols-2 rounded-2xl bg-slate-100 p-1 text-xs font-black dark:bg-white/10">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className={`rounded-xl px-4 py-2.5 transition ${mode === 'login' ? 'bg-white text-blue-700 shadow-sm dark:bg-slate-900 dark:text-blue-200' : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-white'}`}
            >
              Connexion
            </button>
            <button
              type="button"
              onClick={() => switchMode('register')}
              className={`rounded-xl px-4 py-2.5 transition ${mode === 'register' ? 'bg-white text-blue-700 shadow-sm dark:bg-slate-900 dark:text-blue-200' : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-white'}`}
            >
              Créer un compte
            </button>
          </div>

          <form onSubmit={submit} className="space-y-4">
            {mode === 'register' && (
              <Field icon={<UserRound size={15} />} label="Nom complet">
                <input
                  className="input-field"
                  value={form.full_name}
                  onChange={e => update('full_name', e.target.value)}
                  placeholder="Votre nom complet"
                  autoComplete="name"
                  required
                  minLength={2}
                />
              </Field>
            )}

            <Field icon={<Mail size={15} />} label="Email">
              <input
                className="input-field"
                type="email"
                value={form.email}
                onChange={e => update('email', e.target.value)}
                placeholder="exemple@email.com"
                autoComplete="email"
                required
              />
            </Field>

            <Field icon={<LockKeyhole size={15} />} label="Mot de passe">
              <PasswordBox
                value={form.password}
                onChange={value => update('password', value)}
                visible={showPassword}
                onToggle={() => setShowPassword(v => !v)}
                placeholder="Votre mot de passe"
                autoComplete="off"
                minLength={mode === 'register' ? 6 : 1}
              />
            </Field>

            {mode === 'register' && (
              <Field icon={<LockKeyhole size={15} />} label="Confirmer le mot de passe">
                <PasswordBox
                  value={form.confirmPassword}
                  onChange={value => update('confirmPassword', value)}
                  visible={showConfirmPassword}
                  onToggle={() => setShowConfirmPassword(v => !v)}
                  placeholder="Répétez votre mot de passe"
                  autoComplete="off"
                  minLength={6}
                />
              </Field>
            )}

            <Button type="submit" variant="primary" size="lg" className="w-full" loading={loading} rightIcon={<ArrowRight size={16} />}>
              {mode === 'login' ? 'Se connecter' : 'Créer le compte'}
            </Button>
          </form>

          <div className="mt-6 rounded-2xl border border-blue-100 bg-blue-50/70 p-4 dark:border-blue-400/10 dark:bg-blue-500/10">
            <div className="flex items-start gap-3">
              <div className="grid h-9 w-9 shrink-0 place-items-center rounded-2xl bg-white text-blue-600 shadow-sm dark:bg-white/10 dark:text-blue-200">
                <Sparkles size={16} />
              </div>
              <p className="text-xs leading-5 text-slate-600 dark:text-slate-300">
                Après connexion, vous serez redirigé vers votre dashboard avec un message de bienvenue et l’accès aux documents, notifications et historiques.
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}

function PasswordBox({ value, onChange, visible, onToggle, placeholder, autoComplete, minLength }) {
  return (
    <div className="relative">
      <input
        className="input-field pr-12"
        type={visible ? 'text' : 'password'}
        value={value}
        onChange={e => onChange(e.target.value)}
        placeholder={placeholder}
        autoComplete={autoComplete}
        data-lpignore="true"
        data-1p-ignore="true"
        data-bwignore="true"
        required
        minLength={minLength}
      />
      <button
        type="button"
        onClick={onToggle}
        className="absolute right-3 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-blue-700 dark:hover:bg-white/10 dark:hover:text-blue-200"
        aria-label={visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
      >
        {visible ? <EyeOff size={17} /> : <Eye size={17} />}
      </button>
    </div>
  )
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
