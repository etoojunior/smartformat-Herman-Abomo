import { createContext, useContext, useReducer } from 'react'

const WorkflowContext = createContext()

const initialState = {
  uploadedFile: null,
  filePath: '',
  sourceFilePath: '',
  documentSessionId: '',
  originalFilename: '',
  extractedText: '',
  documentType: null,
  textLength: 0,
  preview: '',
  detectedSections: [],
  sectionDetails: [],
  sectionsContent: {},
  visualManifest: {},
  improvedSections: {},
  aiCorrectionApplied: false,
  extractedMeta: {},
  foundData: {},
  missingFields: [],
  formData: {},
  formDefinition: null,
  generatedFilename: '',
  resultData: null,
  timings: {
    analysisSeconds: null,
    generationSeconds: null,
    totalSeconds: null,
  },
  currentStep: 0,
  error: null,
}

function mergeTimings(current = {}, incoming = {}) {
  const next = { ...current, ...incoming }
  const analysis = Number(next.analysisSeconds)
  const generation = Number(next.generationSeconds)
  if (Number.isFinite(analysis) && Number.isFinite(generation)) {
    next.totalSeconds = analysis + generation
  }
  return next
}

function workflowReducer(state, action) {
  switch (action.type) {
    case 'SET_UPLOAD':
      return {
        ...state,
        uploadedFile: action.payload.file,
        filePath: action.payload.filePath || action.payload.file_path || action.payload.file_path_source || action.payload.sourceFilePath || action.payload.source_file_path || '',
        sourceFilePath: action.payload.sourceFilePath || action.payload.source_file_path || action.payload.sourcePath || action.payload.source_path || action.payload.filePath || action.payload.file_path || '',
        documentSessionId: action.payload.documentSessionId || action.payload.document_session_id || action.payload.sessionId || action.payload.session_id || '',
        originalFilename: action.payload.originalFilename || action.payload.original_filename || action.payload.filename || (action.payload.file && action.payload.file.name) || '',
        extractedText: action.payload.text || action.payload.preview || '',
        documentType: action.payload.documentType || action.payload.document_type || null,
        textLength: action.payload.textLength || action.payload.text_length || 0,
        preview: action.payload.preview || action.payload.text || '',
        detectedSections: action.payload.detectedSections || action.payload.detected_sections || action.payload.section_keys || [],
        sectionDetails: action.payload.sectionDetails || action.payload.section_details || action.payload.section_manifest || action.payload.sections_manifest || [],
        sectionsContent: action.payload.sectionsContent || action.payload.sections_content || action.payload.sections_map || {},
        visualManifest: action.payload.visualManifest || action.payload.visual_manifest || action.payload.media_manifest || action.payload.illustration_manifest || {},
        improvedSections: {},
        aiCorrectionApplied: false,
        extractedMeta: action.payload.extractedMeta || action.payload.extracted_meta || action.payload.meta || {},
        foundData: action.payload.extractedMeta || action.payload.extracted_meta || action.payload.meta || {},
        missingFields: action.payload.missingFields || action.payload.missing_fields || action.payload.recommended_missing_fields || [],
        formData: {},
        formDefinition: null,
        generatedFilename: '',
        resultData: null,
        timings: mergeTimings(state.timings, action.payload.timings || {}),
        error: null,
      }
    case 'SET_DOCUMENT_TYPE':
      return {
        ...state,
        documentType: action.payload,
        formData: {},
        formDefinition: null,
        missingFields: [],
        foundData: {},
        error: null,
      }
    case 'SET_SECTIONS':
      return { ...state, detectedSections: action.payload || [] }
    case 'SET_SECTION_DETAILS':
      return { ...state, sectionDetails: action.payload || [] }
    case 'SET_SECTIONS_CONTENT':
      return { ...state, sectionsContent: action.payload || {} }
    case 'SET_VISUAL_MANIFEST':
      return { ...state, visualManifest: action.payload || {} }
    case 'SET_IMPROVED_SECTIONS': {
      const payload = action.payload || {}
      if (payload.sections && typeof payload.sections === 'object') {
        return {
          ...state,
          improvedSections: payload.sections,
          aiCorrectionApplied: Boolean(payload.aiApplied),
        }
      }
      return { ...state, improvedSections: payload, aiCorrectionApplied: true }
    }
    case 'SET_AI_CORRECTION_APPLIED':
      return { ...state, aiCorrectionApplied: Boolean(action.payload) }
    case 'SET_EXTRACTED_META':
      return { ...state, extractedMeta: action.payload, foundData: action.payload }
    case 'SET_MISSING_FIELDS':
      return {
        ...state,
        foundData: action.payload.found || state.foundData,
        missingFields: action.payload.missing_fields || [],
      }
    case 'SET_FORM_DEFINITION':
      return { ...state, formDefinition: action.payload }
    case 'SET_FORM_DATA':
      return { ...state, formData: { ...state.formData, ...action.payload } }
    case 'REPLACE_FORM_DATA':
      return { ...state, formData: action.payload || {} }
    case 'UPDATE_FORM_FIELD':
      return { ...state, formData: { ...state.formData, [action.payload.key]: action.payload.value } }
    case 'SET_GENERATED_FILENAME':
      return { ...state, generatedFilename: action.payload }
    case 'SET_RESULT':
      return {
        ...state,
        resultData: action.payload,
        generatedFilename: (action.payload && action.payload.filename) || state.generatedFilename,
        timings: mergeTimings(state.timings, (action.payload && action.payload.timings) || {}),
      }
    case 'SET_TIMINGS':
      return { ...state, timings: mergeTimings(state.timings, action.payload || {}) }
    case 'SET_STEP':
      return { ...state, currentStep: action.payload }
    case 'SET_ERROR':
      return { ...state, error: action.payload }
    case 'CLEAR_ERROR':
      return { ...state, error: null }
    case 'RESET':
      return { ...initialState }
    default:
      return state
  }
}

export function WorkflowProvider({ children }) {
  const [state, dispatch] = useReducer(workflowReducer, initialState)

  const actions = {
    setUpload: (data) => dispatch({ type: 'SET_UPLOAD', payload: data }),
    setDocumentType: (type) => dispatch({ type: 'SET_DOCUMENT_TYPE', payload: type }),
    setSections: (sections) => dispatch({ type: 'SET_SECTIONS', payload: sections }),
    setSectionDetails: (details) => dispatch({ type: 'SET_SECTION_DETAILS', payload: details }),
    setSectionsContent: (content) => dispatch({ type: 'SET_SECTIONS_CONTENT', payload: content }),
    setVisualManifest: (manifest) => dispatch({ type: 'SET_VISUAL_MANIFEST', payload: manifest }),
    setImprovedSections: (improved) => dispatch({ type: 'SET_IMPROVED_SECTIONS', payload: improved }),
    setAiCorrectionApplied: (value) => dispatch({ type: 'SET_AI_CORRECTION_APPLIED', payload: value }),
    setExtractedMeta: (meta) => dispatch({ type: 'SET_EXTRACTED_META', payload: meta }),
    setMissingFields: (data) => dispatch({ type: 'SET_MISSING_FIELDS', payload: data }),
    setFormDefinition: (form) => dispatch({ type: 'SET_FORM_DEFINITION', payload: form }),
    setFormData: (data) => dispatch({ type: 'SET_FORM_DATA', payload: data }),
    replaceFormData: (data) => dispatch({ type: 'REPLACE_FORM_DATA', payload: data }),
    updateFormField: (key, value) => dispatch({ type: 'UPDATE_FORM_FIELD', payload: { key, value } }),
    setGeneratedFilename: (name) => dispatch({ type: 'SET_GENERATED_FILENAME', payload: name }),
    setResult: (data) => dispatch({ type: 'SET_RESULT', payload: data }),
    setTimings: (data) => dispatch({ type: 'SET_TIMINGS', payload: data }),
    setStep: (step) => dispatch({ type: 'SET_STEP', payload: step }),
    setError: (err) => dispatch({ type: 'SET_ERROR', payload: err }),
    clearError: () => dispatch({ type: 'CLEAR_ERROR' }),
    reset: () => dispatch({ type: 'RESET' }),
  }

  return (
    <WorkflowContext.Provider value={{ state, ...actions }}>
      {children}
    </WorkflowContext.Provider>
  )
}

export function useWorkflow() {
  const ctx = useContext(WorkflowContext)
  if (!ctx) throw new Error('useWorkflow must be used inside WorkflowProvider')
  return ctx
}
