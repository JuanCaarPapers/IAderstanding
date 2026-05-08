'use client'

import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { getBrief } from '@/lib/api'
import type { BriefResponse } from '@/lib/types'
import styles from './BriefModal.module.css'

interface BriefModalProps {
  token: string
  eventId: string
  eventTitle: string
  onClose: () => void
}

type State = 'loading' | 'done' | 'error'

export default function BriefModal({ token, eventId, eventTitle, onClose }: BriefModalProps) {
  const [state, setState] = useState<State>('loading')
  const [brief, setBrief] = useState<BriefResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const dialogRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    async function load() {
      try {
        const data = await getBrief(token, eventId)
        setBrief(data)
        setState('done')
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Error')
        setState('error')
      }
    }
    load()
  }, [token, eventId])

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [onClose])

  useEffect(() => {
    dialogRef.current?.focus()
  }, [])

  return (
    <div
      className={styles.backdrop}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="brief-title"
    >
      <div
        className={styles.modal}
        ref={dialogRef}
        tabIndex={-1}
      >
        <div className={styles.modalHeader}>
          <div>
            <div className={styles.sectionLabel}>BRIEFING DE REUNIÓN</div>
            <h2 id="brief-title" className={styles.eventTitle}>{eventTitle}</h2>
          </div>
          <button
            className={styles.closeBtn}
            onClick={onClose}
            aria-label="Cerrar briefing"
          >
            ✕
          </button>
        </div>

        <div className={styles.modalBody}>
          {state === 'loading' && (
            <div className={styles.skeletonWrap} aria-label="Cargando briefing...">
              {[90, 75, 85, 60, 80, 70].map((w, i) => (
                <div
                  key={i}
                  className={`${styles.skeletonLine} skeleton`}
                  style={{ width: `${w}%` }}
                />
              ))}
            </div>
          )}

          {state === 'error' && (
            <div className={styles.errorState} role="alert">
              <span>⚠ {error ?? 'Error al cargar el briefing.'}</span>
            </div>
          )}

          {state === 'done' && brief && (
            <>
              {brief.sources.length > 0 && (
                <div className={styles.sources}>
                  {brief.sources.map((s, i) => (
                    <span key={i} className={`${styles.sourceTag} ${styles[`source_${s.type}`]}`}>
                      {s.type === 'email' ? '✉' : s.type === 'event' ? '◈' : '◻'} {s.label}
                    </span>
                  ))}
                </div>
              )}
              <div className={styles.content}>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {brief.content}
                </ReactMarkdown>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
