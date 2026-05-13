import axios from 'axios'

const BASE_URL = 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 120000,
})

// Request interceptor
api.interceptors.request.use((config) => {
  return config
})

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'Une erreur est survenue'
    return Promise.reject(new Error(message))
  }
)

// ─── Upload (simple — extraction + type + meta + missing fields) ──
export const uploadDocument = async (file, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)

  const response = await api.post('/api/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) {
        onProgress(Math.round((e.loaded * 100) / e.total))
      }
    },
  })
  return response.data
}

// ─── Process (pipeline complet en 1 appel) ───────────────────
// Retourne : document_type, extracted_meta, missing_fields,
//            sections_content restructurées, ready_to_generate
export const processDocument = async (file, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)

  const response = await api.post('/api/process', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) {
        onProgress(Math.round((e.loaded * 100) / e.total))
      }
    },
  })
  return response.data
}

// ─── Detect document type ─────────────────────────────────
export const detectDocumentType = async (text) => {
  const response = await api.post('/api/detect_document_type', { text })
  return response.data
}

// ─── Detect sections ──────────────────────────────────────
export const detectSections = async (text) => {
  const response = await api.post('/api/detect_sections', { text })
  return response.data
}

// ─── Split sections ───────────────────────────────────────
export const splitSections = async (text, sections) => {
  const response = await api.post('/api/split_sections', { text, sections })
  return response.data
}

// ─── Improve sections ─────────────────────────────────────
export const improveSections = async (sections_content) => {
  const response = await api.post('/api/improve_sections', { sections_content })
  return response.data
}

// ─── Rebuild document ─────────────────────────────────────
export const rebuildDocument = async (sections_content) => {
  const response = await api.post('/api/rebuild_document', { sections_content })
  return response.data
}

// ─── Restructure document ─────────────────────────────────
export const restructureDocument = async (text) => {
  const response = await api.post('/api/restructure_document', { text })
  return response.data
}

// ─── Cover missing fields ─────────────────────────────────
export const getMissingFields = async (document_type, extracted_data) => {
  const response = await api.post('/api/cover/missing-fields', {
    document_type,
    extracted_data,
  })
  return response.data
}

// ─── Forms ────────────────────────────────────────────────
export const getFormTypes = async () => {
  const response = await api.get('/api/forms/types')
  return response.data
}

export const getForm = async (doc_type) => {
  const response = await api.get(`/api/forms/${doc_type}`)
  return response.data
}

// ─── Generate document (binary download) ─────────────────
// Backend expects: { document_type, meta, sections_content, filename? }
export const generateDocument = async ({ document_type, meta, sections_content, filename = 'document' }) => {
  const response = await api.post(
    '/api/generate',
    { document_type, meta, sections_content, filename },
    { responseType: 'blob' }
  )
  return response
}

// ─── Text utilities ───────────────────────────────────────
export const formatText = async (text, document_type) => {
  const response = await api.post('/api/format', { text, document_type })
  return response.data
}

export const correctText = async (text) => {
  const response = await api.post('/api/correct', { text })
  return response.data
}

export const summarizeText = async (text) => {
  const response = await api.post('/api/summarize', { text })
  return response.data
}

// ─── Helper: trigger file download ───────────────────────
export const downloadBlob = (blob, filename) => {
  const url = window.URL.createObjectURL(new Blob([blob]))
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', filename)
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

export default api
