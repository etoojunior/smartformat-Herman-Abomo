import { createContext, useContext, useReducer } from 'react'

const WorkflowContext = createContext()

const initialState = {
  // Upload step
  uploadedFile: null,
  extractedText: '',
  documentType: null,
  textLength: 0,
  preview: '',

  // Sections
  detectedSections: [],
  sectionsContent: {},

  // Improved
  improvedSections: {},

  // Cover / missing fields
  foundData: {},
  missingFields: [],

  // Form data (user filled)
  formData: {},
  formDefinition: null,

  // Final
  generatedFilename: '',

  // UI
  currentStep: 0,
  error: null,
}

function workflowReducer(state, action) {
  switch (action.type) {
    case 'SET_UPLOAD':
      return {
        ...state,
        uploadedFile: action.payload.file,
        extractedText: action.payload.text,
        documentType: action.payload.documentType,
        textLength: action.payload.textLength,
        preview: action.payload.preview,
      }

    case 'SET_DOCUMENT_TYPE':
      return { ...state, documentType: action.payload }

    case 'SET_SECTIONS':
      return { ...state, detectedSections: action.payload }

    case 'SET_SECTIONS_CONTENT':
      return { ...state, sectionsContent: action.payload }

    case 'SET_IMPROVED_SECTIONS':
      return { ...state, improvedSections: action.payload }

    case 'SET_MISSING_FIELDS':
      return {
        ...state,
        foundData: action.payload.found,
        missingFields: action.payload.missing_fields,
      }

    case 'SET_FORM_DEFINITION':
      return { ...state, formDefinition: action.payload }

    case 'SET_FORM_DATA':
      return { ...state, formData: action.payload }

    case 'UPDATE_FORM_FIELD':
      return {
        ...state,
        formData: { ...state.formData, [action.payload.key]: action.payload.value },
      }

    case 'SET_GENERATED_FILENAME':
      return { ...state, generatedFilename: action.payload }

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
    setSectionsContent: (content) => dispatch({ type: 'SET_SECTIONS_CONTENT', payload: content }),
    setImprovedSections: (improved) => dispatch({ type: 'SET_IMPROVED_SECTIONS', payload: improved }),
    setMissingFields: (data) => dispatch({ type: 'SET_MISSING_FIELDS', payload: data }),
    setFormDefinition: (form) => dispatch({ type: 'SET_FORM_DEFINITION', payload: form }),
    setFormData: (data) => dispatch({ type: 'SET_FORM_DATA', payload: data }),
    updateFormField: (key, value) => dispatch({ type: 'UPDATE_FORM_FIELD', payload: { key, value } }),
    setGeneratedFilename: (name) => dispatch({ type: 'SET_GENERATED_FILENAME', payload: name }),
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
