import { useEffect } from 'react'
import { useWorkflow } from '../context/WorkflowContext'

const MOCK_SECTIONS = {
  introduction: "L'agriculture joue un rôle essentiel dans le développement économique de la région Sud du Cameroun. Cette étude vise à analyser les propriétés physico-chimiques des sols agricoles afin d'évaluer leur fertilité et leur potentiel de production.",
  revue_litterature: "CHAPITRE I - REVUE DE LA LITTÉRATURE\nDe nombreuses études ont été menées sur la composition des sols dans les régions tropicales. Selon Bertrand et al. (2020), les sols latéritiques présentent des propriétés particulières qui influencent directement la productivité agricole.",
  materiel_methodes: "CHAPITRE II - MATÉRIEL ET MÉTHODES\nLes échantillons de sol ont été prélevés dans différentes zones agricoles de la région Sud. Les analyses ont été effectuées au laboratoire de pédologie de l'Université d'Ebolowa selon les protocoles standardisés ISO.",
  resultats_discussion: "CHAPITRE III - RÉSULTATS ET DISCUSSION\nLes résultats montrent une forte variabilité des propriétés physicochimiques entre les différentes zones étudiées. Le pH moyen est de 5.8 ± 0.3, indiquant une acidité modérée favorable aux cultures vivrières.",
  conclusion: "CONCLUSION\nCette étude a permis de caractériser les propriétés des sols agricoles de la région Sud. Les résultats obtenus constituent une base scientifique pour l'amélioration des pratiques agricoles locales.",
  references_bibliographiques: "RÉFÉRENCES BIBLIOGRAPHIQUES\nBertrand, M. et al. (2020). Analyse des sols tropicaux. Presses Universitaires d'Afrique.\nNguema, P. (2021). Agriculture durable en Afrique centrale. IRAD, Yaoundé.",
}

const MOCK_IMPROVED = {
  ...MOCK_SECTIONS,
  introduction: "L'agriculture joue un rôle essentiel dans le développement économique de la région Sud du Cameroun. La présente étude vise à analyser les propriétés physico-chimiques des sols agricoles afin d'évaluer leur fertilité et leur potentiel de production.",
}

export function DemoWorkflow() {
  const { setUpload, setSections, setSectionsContent, setImprovedSections, setMissingFields, setFormData, setFormDefinition, setResult, setStep } = useWorkflow()

  useEffect(() => {
    setUpload({ file: { name: 'Expose_Reseau_5G.docx' }, text: Object.values(MOCK_SECTIONS).join('\n\n'), documentType: 'expose', textLength: 3200, preview: '' })
    setSections(Object.keys(MOCK_SECTIONS))
    setSectionsContent(MOCK_SECTIONS)
    setImprovedSections(MOCK_IMPROVED)
    setMissingFields({ found: { titre: 'Analyse des propriétés des sols agricoles de la région Sud', etudiant: 'Jean Dupont', departement: 'Informatique', annee: '2024 - 2025' }, missing_fields: [{ name: 'encadreur', required: true }, { name: 'filiere', required: true }, { name: 'ville', required: true }, { name: 'membres', required: false }] })
    setFormDefinition({ fields: [{ name: 'encadreur', label: 'Encadreur', type: 'text', required: true }, { name: 'filiere', label: 'Spécialité / Filière', type: 'text', required: true }, { name: 'ville', label: 'Lieu de soutenance', type: 'text', required: true }, { name: 'membres', label: 'Membres du jury', type: 'text', required: false }] })
    setFormData({ encadreur: 'Dr. Martin Anguissa', filiere: 'Informatique', ville: "Université d'Ebolowa", membres: 'Pr. Jean Pierre, Dr. Alice Nguimatta', annee: '2024 - 2025', departement: 'Informatique' })
    setResult({ filename: 'SmartFormat_Expose_Final.docx', pages: 67, score: 96, documentType: 'expose' })
  }, [])

  return null
}
