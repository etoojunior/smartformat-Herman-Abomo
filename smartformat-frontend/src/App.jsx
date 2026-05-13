import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { WorkflowProvider } from './context/WorkflowContext'
import { ToastProvider } from './components/ui/Toast'
import { AppLayout } from './components/layout/AppLayout'
import { AutoWorkflow } from './pages/AutoWorkflow'
import { Documents } from './pages/Documents'
// Legacy manual pages still accessible
import { Dashboard } from './pages/Dashboard'
import { Upload } from './pages/Upload'
import { Analyze } from './pages/Analyze'
import { Improve } from './pages/Improve'
import { MissingFields } from './pages/MissingFields'
import { Configure } from './pages/Configure'
import { Generate } from './pages/Generate'
import { Result } from './pages/Result'

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <WorkflowProvider>
          <BrowserRouter>
            <AppLayout>
              <Routes>
                {/* Main route — fully automatic workflow */}
                <Route path="/" element={<AutoWorkflow />} />
                <Route path="/documents" element={<Documents />} />
                {/* Legacy manual routes */}
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/upload" element={<Upload />} />
                <Route path="/analyze" element={<Analyze />} />
                <Route path="/improve" element={<Improve />} />
                <Route path="/missing" element={<MissingFields />} />
                <Route path="/configure" element={<Configure />} />
                <Route path="/generate" element={<Generate />} />
                <Route path="/result" element={<Result />} />
              </Routes>
            </AppLayout>
          </BrowserRouter>
        </WorkflowProvider>
      </ToastProvider>
    </ThemeProvider>
  )
}
