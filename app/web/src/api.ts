import axios from 'axios'
import type { HistoryItem, ReturnInspection, TokenPair } from './types'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://itr-computation.onrender.com'

export const api = axios.create({ baseURL: API_BASE_URL, timeout: 120_000 })

export function setAccessToken(token?: string) {
  if (token) api.defaults.headers.common.Authorization = `Bearer ${token}`
  else delete api.defaults.headers.common.Authorization
}

export async function inspectFile(file: File) {
  const body = new FormData()
  body.append('file', file)
  return (await api.post<ReturnInspection>('/v1/inspect', body)).data
}

export async function generatePdf(file: File, saveHistory = false) {
  const body = new FormData()
  body.append('file', file)
  return api.post<Blob>('/v1/generate', body, {
    params: { save_history: saveHistory },
    responseType: 'blob',
  })
}

export async function login(email: string, password: string) {
  return (await api.post<TokenPair>('/v1/auth/login', { email, password })).data
}

export async function signup(email: string, displayName: string, password: string) {
  return (await api.post<TokenPair>('/v1/auth/signup', { email, display_name: displayName, password })).data
}

export async function history() {
  return (await api.get<{ items: HistoryItem[] }>('/v1/history')).data.items
}

export async function deleteAccount() {
  await api.delete('/v1/auth/account')
}
