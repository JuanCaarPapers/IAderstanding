export interface User {
  id: string
  email: string
  name: string
  is_admin: boolean
}

export interface Source {
  type: 'email' | 'event' | 'doc'
  id: string
  title: string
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
