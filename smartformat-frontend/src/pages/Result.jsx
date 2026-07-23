import { useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { CheckCircle, Download, Eye, FileText, RotateCcw } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { WorkflowStepper } from '../components/workflow/WorkflowStepper'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { useWorkflow } from '../context/WorkflowContext'
import { downloadBlob, downloadServerDocument } from '../services/api'
import { downloadStoredDocument } from '../services/historyStore'
import { useToast } from '../components/ui/Toast'
import { formatDuration, getDisplayNameFromMeta, getDisplaySectionEntries, getSectionDisplayLabel, getSectionSnippet, getVisualStats, pickFirst } from '../utils/documentData'

const DOC_LABELS = { memoire: 'Mémoire', rapport_stage: 'Rapport de stage', rapport_projet: 'Rapport de projet', expose: 'Exposé', demande: 'Demande' }

export function Result() {
  const navigate = useNavigate()
  const toast = useToast()
  const { state: { documentType, resultData, sectionsContent, formData, extractedMeta, timings: workflowTimings, detectedSections, sectionDetails, visualManifest }, reset } = useWorkflow()
  const result = resultData || {}
  const resultDocType = result.documentType || documentType
  const displaySections = useMemo(() => getDisplaySectionEntries(sectionsContent || {}, detectedSections, sectionDetails, { documentType: resultDocType, visualManifest }), [sectionsContent, detectedSections, sectionDetails, resultDocType, visualManifest])
  const visualStats = useMemo(() => result.visualStats || getVisualStats(visualManifest, sectionsContent || {}), [result.visualStats, visualManifest, sectionsContent])
  const sections = displaySections.map(([key]) => key)
  const sectionsCount = result.sectionsCount ?? sections.length
  const filename = result.filename || 'Document_Final.docx'
  const meta = result.formData || formData || {}
  const sourceMeta = result.extractedMeta || extractedMeta || {}
  const now = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date())
  const school = pickFirst(meta.etablissement, meta.universite, sourceMeta.etablissement, sourceMeta.universite)
  const department = pickFirst(meta.departement, sourceMeta.departement)
  const theme = pickFirst(meta.theme, result.title, sourceMeta.theme, 'Document mis en forme avec SmartFormat')
  const supervisor = pickFirst(meta.encadreur, meta.enseignant, meta.encadreur_academique, sourceMeta.encadreur, sourceMeta.enseignant, sourceMeta.encadreur_academique)
  const author = getDisplayNameFromMeta(meta)
  const coverPreviewUrl = result.coverPreviewUrl || result.cover_preview_url
  const timings = result.timings || workflowTimings || {}

  const handleDownload = async () => {
    if (result.blobData && filename) {
      const ok = downloadBlob(result.blobData, filename)
      if (!ok) toast('Téléchargement impossible pour ce fichier.', 'warning')
      return
    }
    if (result.serverId) {
      try {
        const response = await downloadServerDocument(result.serverId)
        downloadBlob(response.data, filename)
      } catch (error) {
        toast(error.message || 'Téléchargement backend impossible.', 'warning')
      }
      return
    }
    if (result.docId) {
      const ok = await downloadStoredDocument(result)
      if (!ok) toast('Fichier local introuvable. Régénérez le document pour le télécharger.', 'warning')
      return
    }
    if (result.downloadUrl) window.open(result.downloadUrl, '_blank')
    else toast('Aucun fichier téléchargeable disponible pour cet aperçu.', 'warning')
  }

  const handleNew = () => { reset(); navigate('/upload') }

  return (
    <PageContainer maxWidth="max-w-6xl">
      <PageHeader eyebrow="Résultat" title="Résultat final" subtitle="Téléchargez le DOCX généré ou relancez un nouveau traitement." />
      <WorkflowStepper currentStep={5} />

      <div className="mb-5 rounded-[1.75rem] border border-emerald-200 bg-gradient-to-br from-emerald-50 to-blue-50 p-5 transition-colors duration-300 dark:border-emerald-400/25 dark:from-emerald-400/10 dark:to-blue-400/10 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-4">
            <div className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-emerald-100 text-emerald-600 dark:bg-emerald-400/10 dark:text-emerald-300"><CheckCircle size={24} /></div>
            <div className="min-w-0">
              <h2 className="text-lg font-black text-emerald-800 dark:text-emerald-100">Document généré avec succès</h2>
              <p className="mt-1 truncate text-sm text-slate-600 dark:text-slate-300">{filename}</p>
            </div>
          </div>
          <Badge variant="green" dot>{now}</Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="card p-5">
          <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="font-black text-slate-900 dark:text-white">Aperçu final</h3>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Aperçu synthétique basé sur les données réelles. Le rendu Word complet nécessite un aperçu image/PDF côté backend.</p>
            </div>
            <Badge variant="indigo">{DOC_LABELS[resultDocType] || 'Document'}</Badge>
          </div>

          {coverPreviewUrl ? (
            <div className="mx-auto max-w-[520px] overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-700 dark:bg-slate-950/70">
              <img src={coverPreviewUrl} alt="Aperçu de la première page" className="w-full object-contain" />
            </div>
          ) : (
            <div className="mx-auto max-w-[520px] overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition-colors duration-300 dark:border-slate-700 dark:bg-slate-950/70">
              <div className="border-b border-slate-100 px-5 py-5 text-center dark:border-slate-800">
                <FileText size={22} className="mx-auto mb-3 text-blue-600 dark:text-blue-300" />
                <div className="text-xs font-black uppercase tracking-widest text-slate-600 dark:text-slate-300">{school || DOC_LABELS[resultDocType] || 'Document'}</div>
                {department && <div className="mt-1 text-xs font-bold text-slate-500 dark:text-slate-400">{department}</div>}
              </div>
              <div className="border-b border-slate-100 px-5 py-5 text-center dark:border-slate-800">
                <div className="text-sm font-black leading-snug text-slate-900 dark:text-white sm:text-base">{theme}</div>
                {supervisor && <div className="mt-3 text-xs text-slate-500 dark:text-slate-400">Encadreur / Enseignant : {supervisor}</div>}
              </div>
              <div className="space-y-2 px-5 py-4">
                <Meta label="Présenté par" value={author} />
                <Meta label="Année académique" value={pickFirst(meta.annee_academique, meta.annee, sourceMeta.annee_academique, sourceMeta.annee, '—')} />
                <Meta label="Sections détectées" value={sectionsCount || '—'} />
                <Meta label="Figures" value={visualStats.figures} />
                <Meta label="Tableaux" value={visualStats.tables} />
                <Meta label="Images" value={visualStats.images} />
                <Meta label="Objets Excel/OLE" value={visualStats.excelObjects} />
                <Meta label="Correction IA" value={result.aiCorrectionApplied ? 'Activée' : 'Non appliquée'} />
                <Meta label="Analyse" value={formatDuration(timings.analysisSeconds)} />
                <Meta label="Mise en forme" value={formatDuration(timings.generationSeconds)} />
                <Meta label="Temps total" value={formatDuration(timings.totalSeconds)} />
              </div>
              <div className="bg-slate-50 px-5 py-3 text-center text-[10px] font-bold text-slate-400 dark:bg-white/5 dark:text-slate-500">Aperçu non paginé</div>
            </div>
          )}

          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <Button variant="primary" onClick={handleDownload} leftIcon={<Download size={15} />}>Télécharger DOCX</Button>
            <Button variant="outline" onClick={() => toast('Pour afficher la vraie cover Word ici, le backend devra renvoyer une image ou un PDF de la première page.', 'info')} leftIcon={<Eye size={14} />}>Aperçu complet</Button>
            <Button variant="outline" onClick={handleNew} leftIcon={<RotateCcw size={14} />}>Nouveau document</Button>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="card p-5">
            <h3 className="mb-4 font-black text-slate-900 dark:text-white">Résumé</h3>
            <div className="space-y-3">
              <Stat label="Type" value={DOC_LABELS[resultDocType] || 'Document'} badge />
              <Stat label="Sections détectées" value={sectionsCount || '—'} />
              <Stat label="Figures" value={visualStats.figures} />
              <Stat label="Tableaux" value={visualStats.tables} />
              <Stat label="Objets Excel/OLE" value={visualStats.excelObjects} />
              <Stat label="Fichier" value={filename} />
              <Stat label="Historique" value={result.source === 'backend' ? 'Disponible backend' : result.savedInHistory === false ? 'Non stocké localement' : 'Disponible localement'} />
              <Stat label="Analyse" value={formatDuration(timings.analysisSeconds)} />
              <Stat label="Mise en forme" value={formatDuration(timings.generationSeconds)} />
              <Stat label="Temps total" value={formatDuration(timings.totalSeconds)} />
            </div>
          </div>
          {displaySections.length > 0 && (
            <div className="card p-5">
              <h3 className="mb-3 font-black text-slate-900 dark:text-white">Sections détectées</h3>
              <div className="space-y-2">
                {displaySections.slice(0, 10).map(([key, value, detail]) => (
                  <div key={key} className="rounded-xl bg-slate-50 px-3 py-2 transition-colors duration-300 dark:bg-white/5">
                    <div className="text-xs font-bold text-slate-700 dark:text-slate-200">{getSectionDisplayLabel(key, detail)}</div>
                    <p className="mt-1 line-clamp-2 text-[11px] leading-5 text-slate-500 dark:text-slate-400">{detail?.generated ? detail.preview : getSectionSnippet(value, 120)}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </aside>
      </div>
    </PageContainer>
  )
}

function Meta({ label, value }) { return <div className="flex justify-between gap-4 text-xs"><span className="text-slate-400 dark:text-slate-500">{label} :</span><span className="text-right font-bold text-slate-700 dark:text-slate-200">{value}</span></div> }
function Stat({ label, value, badge = false }) { return <div className="flex items-center justify-between gap-3 border-b border-slate-100 py-2 last:border-b-0 dark:border-white/5"><span className="text-xs text-slate-500 dark:text-slate-400">{label}</span>{badge ? <Badge variant="indigo">{value}</Badge> : <span className="max-w-[58%] truncate text-right text-sm font-black text-slate-900 dark:text-white">{value}</span>}</div> }
