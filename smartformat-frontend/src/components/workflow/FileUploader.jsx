import { useCallback, useRef, useState } from 'react'
import { AlertCircle, FileText, Upload, X } from 'lucide-react'
import { Button } from '../ui/Button'
import { ProgressBar } from '../ui/ProgressBar'
import { Badge } from '../ui/Badge'

export function FileUploader({ onUpload, loading = false, uploadProgress = 0, error = null }) {
  const [dragActive, setDragActive] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [localError, setLocalError] = useState(null)
  const inputRef = useRef(null)
  const ACCEPTED = ['.pdf', '.docx', '.doc', '.txt']
  const MAX_SIZE = 20 * 1024 * 1024

  const validateFile = (file) => {
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ACCEPTED.includes(ext)) return `Format non supporté. Acceptés : ${ACCEPTED.join(', ')}`
    if (file.size > MAX_SIZE) return 'Fichier trop volumineux (max 20 Mo)'
    return null
  }
  const handleFile = useCallback((file) => {
    const err = validateFile(file)
    if (err) { setLocalError(err); return }
    setLocalError(null); setSelectedFile(file)
  }, [])
  const handleDrop = useCallback((e) => { e.preventDefault(); setDragActive(false); const file = e.dataTransfer.files[0]; if (file) handleFile(file) }, [handleFile])
  const removeFile = () => { setSelectedFile(null); if (inputRef.current) inputRef.current.value = '' }
  const formatSize = (bytes) => bytes < 1024 * 1024 ? (bytes / 1024).toFixed(0) + ' Ko' : (bytes / (1024 * 1024)).toFixed(1) + ' Mo'
  const extClass = (name) => ({ pdf: 'text-red-500', docx: 'text-blue-500', doc: 'text-blue-500', txt: 'text-slate-500' }[name.split('.').pop().toLowerCase()] || 'text-slate-500')

  return (
    <div className="flex flex-col gap-4">
      {!selectedFile ? (
        <div onDrop={handleDrop} onDragOver={(e) => { e.preventDefault(); setDragActive(true) }} onDragLeave={() => setDragActive(false)} onClick={() => inputRef.current?.click()} className={`relative cursor-pointer rounded-[1.5rem] border-2 border-dashed p-8 text-center transition-all duration-300 sm:p-14 ${dragActive ? 'scale-[1.005] border-blue-400 bg-blue-50 dark:border-blue-300 dark:bg-blue-400/10' : 'border-slate-200 bg-white/80 hover:border-blue-200 hover:bg-blue-50/40 dark:border-blue-400/10 dark:bg-white/5 dark:hover:bg-blue-400/10'}`}>
          <input ref={inputRef} type="file" accept={ACCEPTED.join(',')} onChange={(e) => { if (e.target.files[0]) handleFile(e.target.files[0]) }} className="hidden" />
          <div className="flex flex-col items-center gap-4">
            <div className={`grid h-16 w-16 place-items-center rounded-3xl transition-all duration-300 ${dragActive ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/25' : 'bg-blue-50 text-blue-600 dark:bg-blue-400/10 dark:text-blue-300'}`}><Upload size={26} /></div>
            <div><p className="mb-1 text-lg font-black text-slate-950 dark:text-white">{dragActive ? 'Déposez votre document ici' : 'Glissez-déposez votre document ici'}</p><p className="text-sm text-slate-500 dark:text-slate-400">ou <span className="font-black text-blue-600 dark:text-blue-300">cliquez pour parcourir</span></p></div>
            <div className="flex flex-wrap items-center justify-center gap-2">{ACCEPTED.map(e => <Badge key={e} variant="blue">{e.toUpperCase()}</Badge>)}</div>
            <p className="text-xs text-slate-400 dark:text-slate-500">Taille max. 20 Mo</p>
          </div>
        </div>
      ) : (
        <div>
          <div className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-slate-50/80 p-4 dark:border-blue-400/10 dark:bg-white/5">
            <div className="grid h-12 w-12 shrink-0 place-items-center rounded-xl border border-slate-200 bg-white dark:border-blue-400/10 dark:bg-slate-950/50"><FileText size={20} className={extClass(selectedFile.name)} /></div>
            <div className="min-w-0 flex-1"><p className="truncate text-sm font-black text-slate-900 dark:text-white">{selectedFile.name}</p><p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{formatSize(selectedFile.size)}</p></div>
            {!loading && <button onClick={removeFile} className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-slate-400 transition hover:bg-red-50 hover:text-red-500 dark:hover:bg-red-500/10"><X size={14} /></button>}
          </div>
          {loading && <div className="mt-3"><ProgressBar value={uploadProgress} animated={uploadProgress < 100} label="Analyse en cours..." /></div>}
          {!loading && <Button variant="primary" size="lg" onClick={() => onUpload(selectedFile)} className="mt-4 w-full" leftIcon={<Upload size={16} />}>Importer et analyser</Button>}
        </div>
      )}
      {(localError || error) && <div className="flex items-start gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-400/20 dark:bg-red-400/10 dark:text-red-200"><AlertCircle size={15} className="mt-0.5 shrink-0" /><span>{localError || error}</span></div>}
    </div>
  )
}
