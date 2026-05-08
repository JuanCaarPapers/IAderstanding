import type { DigestResponse, BriefResponse, Project, User, AuditLogEntry } from './types'

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
    this.name = 'ApiError'
  }
}

async function apiFetch<T>(path: string, token: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!res.ok) throw new ApiError(res.status, `HTTP ${res.status}`)
  return res.json() as Promise<T>
}

export const getDigest    = (token: string) => apiFetch<DigestResponse>('/api/digest', token)
export const getBrief     = (token: string, eventId: string) => apiFetch<BriefResponse>(`/api/brief/${eventId}`, token)
export const getProjects  = (token: string) => apiFetch<Project[]>('/api/projects', token)
export const getMe        = (token: string) => apiFetch<User>('/api/auth/me', token)
export const getAuditLogs = (token: string, module?: string, limit = 20) =>
  apiFetch<AuditLogEntry[]>(`/api/audit?limit=${limit}${module ? `&module=${module}` : ''}`, token)
