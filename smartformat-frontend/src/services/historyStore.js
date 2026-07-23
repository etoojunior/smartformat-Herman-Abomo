import { downloadBlob } from './api'

const DB_NAME = 'smartformat-documents-db'
const STORE_NAME = 'documents'
const DB_VERSION = 1

function openDB() {
  return new Promise((resolve, reject) => {
    if (!('indexedDB' in window)) {
      reject(new Error('Stockage navigateur indisponible'))
      return
    }
    const request = indexedDB.open(DB_NAME, DB_VERSION)
    request.onupgradeneeded = () => {
      const db = request.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id' })
      }
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error || new Error('Erreur IndexedDB'))
  })
}

export async function saveDocumentBlob(id, blob, filename) {
  if (!id || !blob) return false
  const safeBlob = blob instanceof Blob ? blob : new Blob([blob])
  try {
    const db = await openDB()
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).put({ id, blob: safeBlob, filename, savedAt: new Date().toISOString() })
      tx.oncomplete = () => resolve(true)
      tx.onerror = () => reject(tx.error)
    })
    db.close()
    return true
  } catch (error) {
    console.warn('Historique document non sauvegardé:', error)
    return false
  }
}

export async function getDocumentBlob(id) {
  if (!id) return null
  try {
    const db = await openDB()
    const item = await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).get(id)
      req.onsuccess = () => resolve(req.result || null)
      req.onerror = () => reject(req.error)
    })
    db.close()
    return item
  } catch (error) {
    console.warn('Document introuvable dans l’historique:', error)
    return null
  }
}

export async function deleteDocumentBlob(id) {
  if (!id) return false
  try {
    const db = await openDB()
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).delete(id)
      tx.oncomplete = () => resolve(true)
      tx.onerror = () => reject(tx.error)
    })
    db.close()
    return true
  } catch {
    return false
  }
}

export async function downloadStoredDocument(doc) {
  if (doc?.blobData) return downloadBlob(doc.blobData, doc.filename || 'SmartFormat_document.docx')
  const stored = await getDocumentBlob(doc?.docId)
  if (!stored?.blob) return false
  return downloadBlob(stored.blob, stored.filename || doc.filename || 'SmartFormat_document.docx')
}
