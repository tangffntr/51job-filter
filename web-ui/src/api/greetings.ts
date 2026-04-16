import { http } from '../lib/http'
import type { Greeting } from '../types'

export function getGreetings(params?: { page?: number; page_size?: number }) {
  const query: Record<string, string> = {}
  if (params?.page) query.page = String(params.page)
  if (params?.page_size) query.page_size = String(params.page_size)
  return http.get<{ items: Greeting[]; total: number }>('/api/greetings', query)
}

export function sendGreeting(data: { resume_id: string; job_id: string; message?: string }) {
  return http.post<{ id: string }>('/api/greetings/send', data)
}
