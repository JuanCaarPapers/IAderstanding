'use client'

import { useEffect, useState } from 'react'
import type { User } from '@/lib/types'
import styles from './TopBar.module.css'

interface TopBarProps {
  user: User | null
  onLogout: () => void
}

function formatDateTime() {
  const now = new Date()
  const date = now.toLocaleDateString('es-ES', {
    weekday: 'short',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).toUpperCase()
  const time = now.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' })
  return { date, time }
}

export default function TopBar({ user, onLogout }: TopBarProps) {
  const [dt, setDt] = useState(formatDateTime())

  useEffect(() => {
    const id = setInterval(() => setDt(formatDateTime()), 30_000)
    return () => clearInterval(id)
  }, [])

  return (
    <header className={styles.bar}>
      <div className={styles.brand}>
        <span className={styles.dot} aria-hidden="true" />
        <span className={styles.brandName}>IANDERSTANDING</span>
      </div>

      <div className={styles.clock} aria-label={`${dt.date} · ${dt.time}`}>
        <span className={styles.date}>{dt.date}</span>
        <span className={styles.sep}>·</span>
        <span className={styles.time}>{dt.time}</span>
      </div>

      <div className={styles.userArea}>
        {user && (
          <>
            <span className={styles.userName}>{user.name.split(' ')[0]}</span>
            <button
              className={styles.logoutBtn}
              onClick={onLogout}
              aria-label="Cerrar sesión"
            >
              ↩
            </button>
          </>
        )}
      </div>
    </header>
  )
}
