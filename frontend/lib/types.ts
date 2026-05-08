export interface User {
  id: string
  email: string
  name: string
  is_admin: boolean
}

export interface Source {
  type: 'email' | 'event' | 'doc'
  id: string
  label: string
  url?: string
}

export interface DigestResponse {
  content: string
  generated_at: string
  sources: Source[]
}

export interface BriefResponse {
  content: string
  generated_at: string
  sources: Source[]
  event_title?: string
}

export interface Project {
  id: string
  name: string
  keywords: string[]
  is_active: boolean
  created_at: string
}

export interface AuditLogEntry {
  id: string
  module: string
  sources: Source[] | null
  tokens_input: number
  tokens_output: number
  tokens_cached: number
  error: string | null
  created_at: string
}
