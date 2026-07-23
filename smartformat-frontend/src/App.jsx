import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { WorkflowProvider } from './context/WorkflowContext'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './components/ui/Toast'
import { AppLayout } from './components/layout/AppLayout'
import { Home } from './pages/Home'
import { Dashboard } from './pages/Dashboard'
import { Documents } from './pages/Documents'
import { Upload } from './pages/Upload'
import { Analyze } from './pages/Analyze'
import { MissingFields } from './pages/MissingFields'
import { Configure } from './pages/Configure'
import { Generate } from './pages/Generate'
import { Result } from './pages/Result'
import { SettingsPage } from './pages/Settings'
import { LoginPage } from './pages/Login'
import { NotificationsPage } from './pages/Notifications'
import { HistoryPage } from './pages/History'

function AppPage({ children }) {
  return <AppLayout>{children}</AppLayout>
}

function LoadingSession() {
  return (
    <AppPage>
      <div className="grid min-h-[55vh] place-items-center px-4 text-center">
        <div className="card max-w-sm p-6">
          <div className="mx-auto mb-3 h-9 w-9 animate-pulse rounded-2xl bg-blue-100 dark:bg-blue-400/10" />
          <p className="text-sm font-black text-slate-800 dark:text-slate-100">Vérification de la session...</p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">SmartFormat prépare votre espace sécurisé.</p>
        </div>
      </div>
    </AppPage>
  )
}

function RequireAuth({ children }) {
  const location = useLocation()
  const { isAuthenticated, loading } = useAuth()

  if (loading) return <LoadingSession />
  if (!isAuthenticated) return <Navigate to="/login" state={{ from: location }} replace />
  return children
}

function RequireAdmin({ children }) {
  const { user, loading, isAuthenticated } = useAuth()
  const location = useLocation()

  if (loading) return <LoadingSession />
  if (!isAuthenticated) return <Navigate to="/login" state={{ from: location }} replace />
  if (user?.role !== 'admin') return <Navigate to="/dashboard" replace />
  return children
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <WorkflowProvider>
            <BrowserRouter>
              <Routes>
                <Route path="/" element={<AppPage><Home /></AppPage>} />
                <Route path="/login" element={<LoginPage />} />

                <Route path="/dashboard" element={<RequireAuth><AppPage><Dashboard /></AppPage></RequireAuth>} />
                <Route path="/documents" element={<RequireAuth><AppPage><Documents /></AppPage></RequireAuth>} />
                <Route path="/notifications" element={<RequireAuth><AppPage><NotificationsPage /></AppPage></RequireAuth>} />
                <Route path="/settings" element={<RequireAuth><AppPage><SettingsPage /></AppPage></RequireAuth>} />

                <Route path="/history" element={<RequireAdmin><AppPage><HistoryPage /></AppPage></RequireAdmin>} />

                <Route path="/upload" element={<RequireAuth><AppPage><Upload /></AppPage></RequireAuth>} />
                <Route path="/analyze" element={<RequireAuth><AppPage><Analyze /></AppPage></RequireAuth>} />
                <Route path="/missing" element={<RequireAuth><AppPage><MissingFields /></AppPage></RequireAuth>} />
                <Route path="/configure" element={<RequireAuth><AppPage><Configure /></AppPage></RequireAuth>} />
                <Route path="/generate" element={<RequireAuth><AppPage><Generate /></AppPage></RequireAuth>} />
                <Route path="/result" element={<RequireAuth><AppPage><Result /></AppPage></RequireAuth>} />

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </BrowserRouter>
          </WorkflowProvider>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  )
}
