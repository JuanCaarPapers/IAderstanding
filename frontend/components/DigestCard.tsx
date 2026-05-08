'use client'

import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { getDigest } from '@/lib/api'
import type { DigestResponse, Source } from '@/lib/types'
import styles from './DigestCard.module.css'

const STORAGE_KEY = 'ianderstanding:digest'

function isStale(generatedAt: string): boolean {
  return new Date(generatedAt).toDateString() !== new Date().toDateString()
}

interface DigestCardProps {
  token: string
  onMeetingsFound: (meetings: Source[]) => void
}

type State = 'idle' | 'loading' | 'done' | 'error'

export default function DigestCard({ token, onMeetingsFound }: DigestCardProps) {
  const [state, setState] = useState<State>('idle')
  const [digest, setDigest] = useState<DigestResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved) {
      try {
        const parsed: DigestResponse = JSON.parse(saved)
        setDigest(parsed)
        const meetings = parsed.sources.filter(s => s.type === 'event')
        onMeetingsFound(meetings)
        setState('done')
      } catch {
        localStorage.removeItem(STORAGE_KEY)
      }
    }
  }, [])

  async function generate() {
    setState('loading')
    setError(null)
    try {
      const data = await getDigest(token)
      setDigest(data)
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
      const meetings = data.sources.filter(s => s.type === 'event')
      onMeetingsFound(meetings)
      setState('done')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error desconocido')
      setState('error')
    }
  }

  const emailCount = digest?.sources.filter(s => s.type === 'email').length ?? 0
  const eventCount = digest?.sources.filter(s => s.type === 'event').length ?? 0
  const docCount   = digest?.sources.filter(s => s.type === 'doc').length ?? 0

  return (
    <section className={styles.card} aria-labelledby="digest-title">
      <div className={styles.header}>
        <div>
          <div className={styles.sectionLabel}>BRIEFING DE HOY</div>
          <h2 id="digest-title" className={styles.title}>Resumen ejecutivo</h2>
        </div>
        <button
          className={styles.generateBtn}
          onClick={generate}
          disabled={state === 'loading'}
          aria-busy={state === 'loading'}
        >
          {state === 'loading' ? (
            <span className={styles.spinner} aria-hidden="true" />
          ) : (
            <span aria-hidden="true">↻</span>
          )}
          {state === 'loading' ? 'Generando...' : state === 'done' ? 'Actualizar' : 'Generar Digest'}
        </button>
      </div>

      <div className={styles.body}>
        {state === 'idle' && (
          <div className={styles.emptyState}>
            <p>Pulsa <strong>Generar Digest</strong> para sintetizar tu jornada.</p>
          </div>
        )}

        {state === 'loading' && (
          <div className={styles.skeletonWrap} aria-label="Cargando digest...">
            <div className={`${styles.skeletonLine} skeleton`} style={{ width: '90%' }} />
            <div className={`${styles.skeletonLine} skeleton`} style={{ width: '80%' }} />
            <div className={`${styles.skeletonLine} skeleton`} style={{ width: '85%' }} />
            <div className={`${styles.skeletonLine} skeleton`} style={{ width: '70%' }} />
            <div className={`${styles.skeletonLine} skeleton`} style={{ width: '88%' }} />
          </div>
        )}

        {state === 'error' && (
          <div className={styles.errorState} role="alert">
            <span className={styles.errorIcon} aria-hidden="true">⚠</span>
            <span>{error ?? 'Error al generar el digest.'}</span>
            <button className={styles.retryBtn} onClick={generate}>
              Reintentar
            </button>
          </div>
        )}

        {state === 'done' && digest && (
          <>
            {isStale(digest.generated_at) && (
              <div className={styles.staleWarning}>
                Digest del {new Date(digest.generated_at).toLocaleDateString('es-ES')} — pulsa Actualizar
              </div>
            )}
            <div className={styles.meta}>
              {emailCount > 0 && <span>{emailCount} emails</span>}
              {eventCount > 0 && <span>{eventCount} eventos</span>}
              {docCount > 0   && <span>{docCount} docs</span>}
              {digest.generated_at && (
                <span className={styles.timestamp}>
                  {new Date(digest.generated_at).toLocaleTimeString('es-ES', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </span>
              )}
            </div>
            <div className={styles.content}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {digest.content}
              </ReactMarkdown>
            </div>
          </>
        )}
      </div>
    </section>
  )
}
