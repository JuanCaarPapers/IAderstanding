'use client'

import { useState } from 'react'
import type { Source } from '@/lib/types'
import BriefModal from './BriefModal'
import styles from './MeetingsSection.module.css'

interface MeetingsSectionProps {
  token: string
  meetings: Source[]
}

interface SelectedMeeting {
  id: string
  title: string
}

export default function MeetingsSection({ token, meetings }: MeetingsSectionProps) {
  const [selected, setSelected] = useState<SelectedMeeting | null>(null)

  if (meetings.length === 0) {
    return (
      <section className={styles.section} aria-labelledby="meetings-title">
        <div className={styles.sectionLabel}>REUNIONES DE HOY</div>
        <div className={styles.emptyState}>
          <p>Genera el Digest para ver tus reuniones.</p>
        </div>
      </section>
    )
  }

  return (
    <section className={styles.section} aria-labelledby="meetings-title">
      <div className={styles.sectionLabel} id="meetings-title">REUNIONES DE HOY</div>

      <ul className={styles.list} role="list">
        {meetings.map(meeting => (
          <li key={meeting.id} className={styles.item}>
            <div className={styles.itemLeft}>
              <span className={styles.dot} aria-hidden="true" />
              <span className={styles.meetingTitle}>{meeting.label}</span>
            </div>
            <button
              className={styles.briefBtn}
              onClick={() => setSelected({ id: meeting.id, title: meeting.label })}
            >
              Briefing
              <span aria-hidden="true">→</span>
            </button>
          </li>
        ))}
      </ul>

      {selected && (
        <BriefModal
          token={token}
          eventId={selected.id}
          eventTitle={selected.title}
          onClose={() => setSelected(null)}
        />
      )}
    </section>
  )
}
