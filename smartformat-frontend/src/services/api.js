import axios from 'axios'

export const AUTH_TOKEN_KEY = 'smartformat-token'
export const AUTH_USER_KEY = 'smartformat-user'

export const getStoredToken = () => localStorage.getItem(AUTH_TOKEN_KEY)

export const getStoredUser = () => {
    try { return JSON.parse(localStorage.getItem(AUTH_USER_KEY) || 'null') } catch { return null }
}

export const setAuthSession = ({ token, user } = {}) => {
    if (token) localStorage.setItem(AUTH_TOKEN_KEY, token)
    if (user) localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user))
}

export const clearAuthToken = () => {
    localStorage.removeItem(AUTH_TOKEN_KEY)
    localStorage.removeItem(AUTH_USER_KEY)
}

export const getApiBaseUrl = () => {
    const base =
        import.meta.env.VITE_API_URL || ''
    return base.replace(/\/+$/, '')
}

export const getApiRootUrl = () => {
    return getApiBaseUrl().replace(/\/api\/?$/i, '')
}

export const pickAvatarPath = (profile = {}) => {
    const p = profile || {}
    return (
        p.avatar_url ||
        p.avatarUrl ||
        p.avatar ||
        p.avatar_path ||
        p.avatarPath ||
        p.profile_image_url ||
        p.profileImageUrl ||
        p.photo_url ||
        p.photoUrl ||
        p.photo ||
        p.image_url ||
        p.imageUrl ||
        p.image ||
        p.picture ||
        ''
    )
}

export const normalizeProfilePayload = (payload = {}, base = {}) => {
    const safePayload = payload || {}
    const safeBase = base || {}
    const raw = safePayload.user || safePayload.profile || safePayload.data || safePayload
    const next = {...safeBase, ...(raw || {}) }
    const avatar = pickAvatarPath(raw) || pickAvatarPath(next)

    if (avatar) next.avatar_url = avatar
    next.avatar_cache_key = Date.now()

    return next
}

export const resolveMediaUrl = (path, cacheKey = '') => {
    if (!path) return ''

    const raw = String(path).trim()
    if (!raw) return ''

    if (/^(blob:|data:|https?:\/\/)/i.test(raw)) {
        if (!cacheKey || /^data:/i.test(raw)) return raw
        const sep = raw.includes('?') ? '&' : '?'
        return `${raw}${sep}v=${encodeURIComponent(cacheKey)}`
    }

    let normalized = raw.replace(/\\/g, '/')
    const assetMatch = normalized.match(/(?:^|\/)(uploads|media|static|avatars)\/.+$/i)

    if (assetMatch && assetMatch.index > 0) {
        normalized = normalized.slice(assetMatch.index)
    }

    if (!normalized.startsWith('/')) normalized = `/${normalized}`

    const rootUrl = window.location.origin.replace(':3000', ':8000')
    const baseUrl = `${rootUrl}${normalized}`

    if (!cacheKey) return baseUrl

    const sep = baseUrl.includes('?') ? '&' : '?'
    return `${baseUrl}${sep}v=${encodeURIComponent(cacheKey)}`
}

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || '',
    timeout: 180000,
})

api.interceptors.request.use((config) => {
    const token = getStoredToken()
    if (token) {
        config.headers = config.headers || {}
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

api.interceptors.response.use(
    (response) => response,
    (error) => {
        const message =
            (error.response && error.response.data && error.response.data.detail) ||
            (error.response && error.response.data && error.response.data.message) ||
            error.message ||
            'Erreur inconnue'
        return Promise.reject(new Error(message))
    }
)

export const registerUser = async({ full_name, email, password }) => {
    const response = await api.post('/api/auth/register', { full_name, email, password })
    return response.data
}

export const loginUser = async({ email, password }) => {
    const response = await api.post('/api/auth/login', { email, password })
    return response.data
}

export const getCurrentUser = async() => {
    const response = await api.get('/api/auth/me')
    return response.data
}

export const getProfile = async() => {
    const response = await api.get('/api/profile/me')
    return response.data
}

export const updateProfile = async(payload) => {
    const response = await api.patch('/api/profile/me', payload)
    return response.data
}

export const uploadProfileAvatar = async(file) => {
    const form = new FormData()
    form.append('file', file)
    const response = await api.post('/api/profile/me/avatar', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
}

export const deleteProfileAvatar = async() => {
    const response = await api.delete('/api/profile/me/avatar')
    return response.data
}

export const changeProfilePassword = async({ current_password, new_password }) => {
    const response = await api.patch('/api/profile/me/password', { current_password, new_password })
    return response.data
}

export const listNotifications = async() => {
    const response = await api.get('/api/notifications')
    return response.data
}

export const markNotificationRead = async(notificationId) => {
    const response = await api.patch(`/api/notifications/${notificationId}/read`)
    return response.data
}

export const markAllNotificationsRead = async() => {
    const response = await api.patch('/api/notifications/read-all')
    return response.data
}

export const listServerDocuments = async() => {
    const response = await api.get('/api/documents')
    return response.data
}

export const listAdminDocuments = async() => {
    const response = await api.get('/api/admin/documents')
    return response.data
}

export const downloadServerDocument = async(documentId) => {
    const response = await api.get(`/api/documents/${documentId}/download`, { responseType: 'blob' })
    return response
}

export const deleteServerDocument = async(documentId) => {
    const response = await api.delete(`/api/documents/${documentId}`)
    return response.data
}

export const listAdminHistory = async(limit = 250) => {
    const response = await api.get('/api/history', { params: { limit } })
    return response.data
}

export const processDocument = async(file, documentTypeHint, onProgress) => {
    const form = new FormData()
    form.append('file', file)
    if (documentTypeHint) form.append('document_type', documentTypeHint)

    const response = await api.post('/api/process', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => {
            if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
        },
    })

    return response.data
}

export const uploadDocument = async(file, onProgress) => {
    const form = new FormData()
    form.append('file', file)

    const response = await api.post('/api/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => {
            if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
        },
    })

    return response.data
}

export const detectSections = async(text) => {
    const response = await api.post('/api/detect_sections', { text })
    return response.data
}

export const splitSections = async(text, sections) => {
    const response = await api.post('/api/split_sections', { text, sections })
    return response.data
}

export const improveSections = async(sections_content, options = {}) => {
    const response = await api.post('/api/improve_sections', {
        sections_content,
        enable_ai_correction: Boolean(options.enable_ai_correction),
        correction_mode: 'light',
    })
    return response.data
}

export const getMissingFields = async(document_type, extracted_data) => {
    const response = await api.post('/api/cover/missing-fields', { document_type, extracted_data })
    return response.data
}

export const getFormTypes = async() => {
    const response = await api.get('/api/forms/types')
    return response.data
}

export const getForm = async(doc_type) => {
    const response = await api.get(`/api/forms/${doc_type}`)
    return response.data
}

export const generateDocument = async({
    document_type,
    meta = {},
    sections_content,
    filename,
    source_file_path,
    file_path,
    document_session_id,
    visual_manifest = {},
    enable_ai_correction = false,
    correction_mode = 'light',
}) => {
    const safeCorrectionMode = 'light'
    const options = {
        ...((meta && meta.options) || {}),
        enable_ai_correction,
        correction_mode: safeCorrectionMode,
    }

    const response = await api.post(
        '/api/generate', {
            document_type,
            meta: {...meta, options },
            sections_content,
            filename: filename || 'document',
            source_file_path,
            file_path,
            document_session_id,
            visual_manifest,
            enable_ai_correction,
            correction_mode: safeCorrectionMode,
        }, { responseType: 'blob' }
    )

    return response
}

export const formatText = async(text, document_type) => {
    const response = await api.post('/api/format', { text, document_type })
    return response.data
}

export const downloadBlob = (blob, filename) => {
    if (!blob) return false

    const safeBlob = blob instanceof Blob ? blob : new Blob([blob])
    const url = window.URL.createObjectURL(safeBlob)
    const link = document.createElement('a')

    link.href = url
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()
    link.remove()

    window.setTimeout(() => window.URL.revokeObjectURL(url), 600)

    return true
}

export default api