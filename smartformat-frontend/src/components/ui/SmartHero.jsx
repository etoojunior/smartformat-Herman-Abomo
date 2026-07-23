import { useEffect, useState } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { FileText, Sparkles, CheckCircle2 } from 'lucide-react'

function useSmallScreen() {
  const [isSmall, setIsSmall] = useState(false)

  useEffect(() => {
    const media = window.matchMedia('(max-width: 900px)')
    const sync = () => setIsSmall(media.matches)
    sync()
    media.addEventListener?.('change', sync)
    return () => media.removeEventListener?.('change', sync)
  }, [])

  return isSmall
}

export function FloatingDocuments() {
  const reduceMotion = useReducedMotion()
  const isSmall = useSmallScreen()
  const animate = !reduceMotion && !isSmall

  return (
    <div className="hero-docs" aria-hidden="true">
      <motion.div
        className="hero-orbit hero-orbit-one"
        animate={animate ? { rotate: 360 } : undefined}
        transition={animate ? { repeat: Infinity, duration: 18, ease: 'linear' } : undefined}
      />
      <motion.div
        className="hero-orbit hero-orbit-two"
        animate={animate ? { rotate: -360 } : undefined}
        transition={animate ? { repeat: Infinity, duration: 24, ease: 'linear' } : undefined}
      />
      <motion.div
        className="hero-doc hero-doc-main"
        animate={animate ? { y: [0, -10, 0], rotate: [-5, -2, -5] } : undefined}
        transition={animate ? { repeat: Infinity, duration: 4.5, ease: 'easeInOut' } : undefined}
      >
        <div className="doc-line w-16" />
        <div className="doc-line w-24" />
        <div className="doc-line w-20" />
        <div className="doc-image"><FileText size={20} /></div>
      </motion.div>
      <motion.div
        className="hero-doc hero-doc-back"
        animate={animate ? { y: [0, 8, 0], rotate: [8, 11, 8] } : undefined}
        transition={animate ? { repeat: Infinity, duration: 5.2, ease: 'easeInOut' } : undefined}
      >
        <div className="doc-line w-14" />
        <div className="doc-line w-20" />
        <div className="doc-line w-12" />
      </motion.div>
      <motion.div
        className="hero-check"
        animate={animate ? { scale: [1, 1.08, 1], y: [0, -4, 0] } : undefined}
        transition={animate ? { repeat: Infinity, duration: 3.6, ease: 'easeInOut' } : undefined}
      >
        <CheckCircle2 size={26} />
      </motion.div>
      <motion.span className="hero-sparkle s1" animate={animate ? { opacity: [0.2, 1, 0.2], scale: [0.8, 1.25, 0.8] } : undefined} transition={animate ? { repeat: Infinity, duration: 2.6 } : undefined} />
      <motion.span className="hero-sparkle s2" animate={animate ? { opacity: [0.2, 1, 0.2], scale: [0.8, 1.2, 0.8] } : undefined} transition={animate ? { repeat: Infinity, duration: 3.1, delay: 0.4 } : undefined} />
      <motion.span className="hero-sparkle s3" animate={animate ? { opacity: [0.2, 1, 0.2], scale: [0.8, 1.15, 0.8] } : undefined} transition={animate ? { repeat: Infinity, duration: 2.9, delay: 0.8 } : undefined} />
    </div>
  )
}

export function SmartHero({ badge = 'SmartFormat', title = 'Mise en forme intelligente', subtitle, action, compact = false }) {
  return (
    <motion.section className={`smart-hero ${compact ? 'compact' : ''}`} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45, ease: 'easeOut' }}>
      <div className="smart-hero-content">
        <div className="hero-badge"><Sparkles size={14} /> {badge}</div>
        <h1>{title}</h1>
        <p>{subtitle || 'Importez, analysez, prévisualisez et téléchargez vos documents mis en forme en quelques clics.'}</p>
        {action && <div className="mt-6">{action}</div>}
      </div>
      <FloatingDocuments />
    </motion.section>
  )
}
