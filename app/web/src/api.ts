import axios from 'axios'
import type { ReturnInspection } from './types'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://itr-computation.onrender.com'
export const api = axios.create({ baseURL: API_BASE_URL, timeout: 120_000 })

export async function inspectFile(file: File) {
  const body = new FormData()
  body.append('file', file)
  return (await api.post<ReturnInspection>('/v1/inspect', body)).data
}

export async function generatePdf(file: File) {
  const body = new FormData()
  body.append('file', file)
  return api.post<Blob>('/v1/generate', body, { responseType: 'blob' })
}
