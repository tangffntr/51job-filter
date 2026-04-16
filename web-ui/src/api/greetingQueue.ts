import { http } from '../lib/http'
import type { GreetingQueueList, GreetingTemplates, ApiResponse } from '../types'

export function addToQueue(items: Array<{
  encrypt_user_id: string
  user_name: string
  job_id: string
  job_name: string
  message: string
}>) {
  return http.post<ApiResponse<{ added: number; skipped: number }>>('/api/greeting-queue', { items })
}

export function getGreetingQueue(params?: {
  status?: string
  job_id?: string
  page?: number
  page_size?: number
}) {
  const query: Record<string, string> = {}
  if (params?.status) query.status = params.status
  if (params?.job_id) query.job_id = params.job_id
  if (params?.page) query.page = String(params.page)
  if (params?.page_size) query.page_size = String(params.page_size)
  return http.get<ApiResponse<GreetingQueueList>>('/api/greeting-queue', query)
    .then(res => res.data)
}

export function deleteQueueItem(id: number) {
  return http.delete(`/api/greeting-queue/${id}`)
}

export function clearQueue(status?: string) {
  return http.post<ApiResponse<{ cleared: number }>>('/api/greeting-queue/clear', status ? { status } : {})
}

export function getGreetingTemplates() {
  return http.get<ApiResponse<GreetingTemplates>>('/api/greeting-queue/templates')
    .then(res => res.data)
}

export function saveGreetingTemplates(data: GreetingTemplates) {
  return http.put<ApiResponse<GreetingTemplates>>('/api/greeting-queue/templates', data)
    .then(res => res.data)
}

export interface AutoChatConfig {
  enabled: boolean
  chat_goal: string
  prompt_template: string
  test_user_ids: string[]
}

export function getAutoChatConfig() {
  return http.get<ApiResponse<AutoChatConfig>>('/api/greeting-queue/auto-chat-config')
    .then(res => res.data)
}

export function saveAutoChatConfig(data: Partial<AutoChatConfig>) {
  return http.put<ApiResponse<AutoChatConfig>>('/api/greeting-queue/auto-chat-config', data)
    .then(res => res.data)
}

export function autoChatGenerate(encrypt_user_id: string, chat_history: Array<{role: string; content: string}>) {
  return http.post<ApiResponse<{success: boolean; reply?: string; error?: string; prompt_preview?: string}>>('/api/greeting-queue/auto-chat-generate', {
    encrypt_user_id,
    chat_history,
  }).then(res => res.data)
}

export function autoChatOptimizePrompt(chat_goal: string) {
  return http.post<ApiResponse<{success: boolean; prompt_template?: string; error?: string}>>('/api/greeting-queue/auto-chat-optimize-prompt', {
    chat_goal,
  }).then(res => res.data)
}
