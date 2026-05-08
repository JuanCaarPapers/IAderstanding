'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { getToken, clearToken } from '@/lib/auth'
import { getMe, getProjects } from '@/lib/api'
import type { User, Project, Source } from '@/lib/types'
import TopBar from '@/components/TopBar'
import SideNav from '@/components/SideNav'
import DigestCard from '@/components/DigestCard'
import MeetingsSection from '@/components/MeetingsSection'
import styles from './dashboard.module.css'

type View = 'today' | 'briefs' | 'projects'

export default function Dashboard() {
  const router = useRouter()
  const [token, setToken] = useState<string | null>(null)
  const [user, setUser] = useState<User | null>(null)
  const [projects, setProjects] = useState<Project[]>([])
  const [meetings, setMeetings] = useState<Source[]>([])
  const [view, setView] = useState<View>('today')

  useEffect(() => {
    const t = getToken()
    if (!t) {
      router.replace('/')
      return
    }
    setToken(t)

    async function bootstrap() {
      try {
        const [u, p] = await Promise.all([getMe(t!), getProjects(t!)])
        setUser(u)
        setProjects(p)
      } catch {
        clearToken()
        router.replace('/')
      }
    }
    bootstrap()
  }, [router])

  function handleLogout() {
    clearToken()
    fetch(`${process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'}/api/auth/logout`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }).catch(() => {})
    router.replace('/')
  }

  if (!token) return null

  const firstName = user?.name.split(' ')[0] ?? '...'

  return (
    <div className={styles.root}>
      <TopBar user={user} onLogout={handleLogout} />

      <div className={styles.layout}>
        <SideNav
          projects={projects}
          activeView={view}
          onViewChange={setView}
        />

        <main className={styles.main} id="main-content">
          <div className={styles.greeting}>
            <p className={styles.greetingLabel}>Buenos días,</p>
            <h1 className={styles.greetingName}>{firstName}.</h1>
          </div>

          {view === 'today' && (
            <div className={styles.stack}>
              <DigestCard
                token={token}
                onMeetingsFound={setMeetings}
              />
              <MeetingsSection
                token={token}
                meetings={meetings}
              />
            </div>
          )}

          {view === 'briefs' && (
            <div className={styles.placeholder}>
              <p>Genera un Digest para acceder a los Briefings de reunión.</p>
            </div>
          )}

          {view === 'projects' && (
            <div className={styles.projectsGrid}>
              {projects.length === 0 ? (
                <div className={styles.placeholder}>
                  <p>No hay proyectos activos.</p>
                </div>
              ) : (
                projects.map(p => (
                  <div key={p.id} className={styles.projectCard}>
                    <div className={styles.projectHeader}>
                      <span className={`${styles.projectStatus} ${p.is_active ? styles.active : styles.inactive}`} aria-hidden="true" />
                      <span className={styles.projectName}>{p.name}</span>
                    </div>
                    {p.keywords.length > 0 && (
                      <div className={styles.keywords}>
                        {p.keywords.slice(0, 5).map(k => (
                          <span key={k} className={styles.keyword}>{k}</span>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          )}
        </main>
      </div>
    </div>
  )
}
