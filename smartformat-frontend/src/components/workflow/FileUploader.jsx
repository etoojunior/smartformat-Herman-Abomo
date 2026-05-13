import { useState, useRef, useCallback } from 'react'
import { Upload, FileText, X, CheckCircle, AlertCircle } from 'lucide-react'
import { Button } from '../ui/Button'
import { ProgressBar } from '../ui/ProgressBar'

export function FileUploader({ onFileSelect, onUpload, loading = false, uploadProgress = 0, error = null }) {
  const [dragActive, setDragActive] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const inputRef = useRef(null)

  const ACCEPTED = ['.pdf', '.docx', '.doc', '.txt']
  const MAX_SIZE = 20 * 1024 * 1024 // 20MB

  const validateFile = (file) => {
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ACCEPTED.includes(ext)) {
      return `Format non supporté. Formats acceptés : ${ACCEPTED.join(', ')}`
    }
    if (file.size > MAX_SIZE) {
      return 'Fichier trop volumineux (max 20 Mo)'
    }
    return null
  }

  const handleFile = useCallback((file) => {
    const err = validateFile(file)
    if (err) {
      alert(err)
      return
    }
    setSelectedFile(file)
    onFileSelect?.(file)
  }, [onFileSelect])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragActive(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }, [handleFile])

  const handleDragOver = (e) => { e.preventDefault(); setDragActive(true) }
  const handleDragLeave = () => setDragActive(false)

  const handleInputChange = (e) => {
    const file = e.target.files[0]
    if (file) handleFile(file)
  }

  const removeFile = () => {
    setSelectedFile(null)
    if (inputRef.current) inputRef.current.value = ''
  }

  const formatSize = (bytes) => {
    if (bytes < 1024) return bytes + ' o'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' Ko'
    return (bytes / (1024 * 1024)).toFixed(1) + ' Mo'
  }

  const getFileIcon = (name) => {
    const ext = name.split('.').pop().toLowerCase()
    const colors = { pdf: 'text-red-500', docx: 'text-blue-500', doc: 'text-blue-500', txt: 'text-slate-500' }
    return colors[ext] || 'text-slate-500'
  }

  return (
    <div className="flex flex-col gap-4">
      {!selectedFile ? (
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onClick={() => inputRef.current?.click()}
          className={`
            relative border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer
            transition-all duration-300
            ${dragActive
              ? 'border-indigo-400 bg-indigo-50/50 dark:bg-indigo-900/20 scale-[1.01] shadow-glow'
              : 'border-slate-200 dark:border-slate-700 hover:border-indigo-300 dark:hover:border-indigo-600 hover:bg-slate-50 dark:hover:bg-slate-800/50'
            }
          `}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,.doc,.txt"
            onChange={handleInputChange}
            className="hidden"
          />

          <div className="flex flex-col items-center gap-4">
            <div className={`w-16 h-16 rounded-2xl flex items-center justify-center transition-all duration-300
              ${dragActive
                ? 'step-active shadow-glow-lg scale-110'
                : 'bg-indigo-100 dark:bg-indigo-900/40'
              }
            `}>
              <Upload size={28} className={dragActive ? 'text-white' : 'text-indigo-500'} />
            </div>

            <div>
              <p className="font-display font-600 text-slate-800 dark:text-slate-200 text-lg">
                {dragActive ? 'Déposez votre fichier ici' : 'Glissez-déposez votre document'}
              </p>
              <p className="text-sm text-slate-400 dark:text-slate-500 mt-1">
                ou <span className="text-indigo-600 dark:text-indigo-400 font-medium">cliquez pour parcourir</span>
              </p>
            </div>

            <div className="flex items-center gap-2 flex-wrap justify-center">
              {ACCEPTED.map((ext) => (
                <span key={ext} className="badge-slate text-[11px]">
                  {ext.toUpperCase()}
                </span>
              ))}
              <span className="text-xs text-slate-400">• Max 20 Mo</span>
            </div>
          </div>
        </div>
      ) : (
        <div className="card p-4">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-slate-100 dark:bg-slate-700 flex items-center justify-center flex-shrink-0">
              <FileText size={22} className={getFileIcon(selectedFile.name)} />
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-medium text-slate-800 dark:text-slate-200 truncate text-sm">
                {selectedFile.name}
              </p>
              <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">
                {formatSize(selectedFile.size)}
              </p>
              {loading && (
                <div className="mt-2">
                  <ProgressBar value={uploadProgress} animated />
                </div>
              )}
            </div>
            {!loading && (
              <button
                onClick={removeFile}
                className="text-slate-400 hover:text-red-500 transition-colors flex-shrink-0"
              >
                <X size={18} />
              </button>
            )}
          </div>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 px-4 py-3 rounded-xl bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 text-sm">
          <AlertCircle size={16} className="flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {selectedFile && !loading && (
        <Button
          variant="primary"
          size="lg"
          onClick={() => onUpload?.(selectedFile)}
          className="w-full justify-center"
        >
          <Upload size={18} />
          Analyser le document
        </Button>
      )}
    </div>
  )
}
