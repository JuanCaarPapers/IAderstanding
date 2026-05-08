'use client'

import type { Project } from '@/lib/types'
import styles from './SideNav.module.css'

interface SideNavProps {
  projects: Project[]
  activeView: 'today' | 'briefs' | 'projects'
  onViewChange: (v: 'today' | 'briefs' | 'projects') => void
}

const NAV_ITEMS = [
  { id: 'today',    label: 'Hoy',       icon: '◈' },
  { id: 'briefs',   label: 'Briefings', icon: '◉' },
  { id: 'projects', label: 'Proyectos', icon: '◫' },
] as const

export default function SideNav({ projects, activeView, onViewChange }: SideNavProps) {
  const activeProjects = projects.filter(p => p.is_active)

  return (
    <nav className={styles.nav} aria-label="Navegación principal">
      <ul className={styles.navList} role="list">
        {NAV_ITEMS.map(item => (
          <li key={item.id}>
            <button
              className={`${styles.navItem} ${activeView === item.id ? styles.active : ''}`}
              onClick={() => onViewChange(item.id)}
              aria-current={activeView === item.id ? 'page' : undefined}
            >
              <span className={styles.navIcon} aria-hidden="true">{item.icon}</span>
              <span className={styles.navLabel}>{item.label}</span>
            </button>
          </li>
        ))}
      </ul>

      {activeProjects.length > 0 && (
        <div className={styles.projectsSection}>
          <div className={styles.sectionLabel}>PROYECTOS ACTIVOS</div>
          <ul className={styles.projectList} role="list">
            {activeProjects.map(p => (
              <li key={p.id} className={styles.projectItem}>
                <span className={styles.projectDot} aria-hidden="true" />
                <span className={styles.projectName}>{p.name}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </nav>
  )
}
