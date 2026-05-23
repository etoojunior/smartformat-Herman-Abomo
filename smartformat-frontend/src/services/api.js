import axios from 'axios'

const BASE_URL = 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 180000,
})

api.interceptors.request.use((config) => config)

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

// ─── Upload simple (extraction + type + meta + missing fields) ──────────────
export const uploadDocument = async (file, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)
  const response = await api.post('/api/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) onProgress(Math.round((e.loaded * 100) / e.total))
    },
  })
  return response.data
}

// ─── Process (pipeline complet — non-destructif) ─────────────────────────────
// Retourne : document_type, extracted_meta, missing_fields,
//            sections_content, ready_to_generate, sections_count
export const processDocument = async (file, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)
  const response = await api.post('/api/process', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) onProgress(Math.round((e.loaded * 100) / e.total))
    },
  })
  return response.data
}

// ─── Detect sections (multi-signal, structural) ──────────────────────────────
export const detectSections = async (text) => {
  const response = await api.post('/api/detect_sections', { text })
  return response.data
}

// ─── Split sections ──────────────────────────────────────────────────────────
export const splitSections = async (text, sections) => {
  const response = await api.post('/api/split_sections', { text, sections })
  return response.data
}

// ─── Improve sections (correction légère, non-destructif) ───────────────────
export const improveSections = async (sections_content) => {
  const response = await api.post('/api/improve_sections', { sections_content })
  return response.data
}

// ─── Cover / missing fields ──────────────────────────────────────────────────
export const getMissingFields = async (document_type, extracted_data) => {
  const response = await api.post('/api/cover/missing-fields', { document_type, extracted_data })
  return response.data
}

// ─── Forms ───────────────────────────────────────────────────────────────────
export const getFormTypes = async () => {
  const response = await api.get('/api/forms/types')
  return response.data
}

export const getForm = async (doc_type) => {
  const response = await api.get(`/api/forms/${doc_type}`)
  return response.data
}

// ─── Generate document (binary download) ────────────────────────────────────
export const generateDocument = async ({ document_type, meta, sections_content, filename = 'document' }) => {
  const response = await api.post(
    '/api/generate',
    { document_type, meta, sections_content, filename },
    { responseType: 'blob' }
  )
  return response
}

// ─── Text utilities ──────────────────────────────────────────────────────────
export const formatText = async (text, document_type) => {
  const response = await api.post('/api/format', { text, document_type })
  return response.data
}

// ─── Helper : déclencher un téléchargement fichier ───────────────────────────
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
