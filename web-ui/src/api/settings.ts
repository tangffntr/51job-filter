import { http } from '../lib/http'
import type { Settings } from '../types'

export function getSettings() {
  return http.get<{ code: number; message: string; data: Settings }>('/api/settings')
    .then(res => {
      const d = res as unknown as { code: number; data: Settings }
      return d.data || d
    })
}

export function getSetting(key: string) {
  return http.get<{ code: number; message: string; data: { key: string; value: unknown } }>(`/api/settings/${key}`)
    .then(res => {
      const d = res as unknown as { code: number; data: { key: string; value: unknown } }
      return d.data?.value
    })
}

export function updateSetting(key: string, value: unknown) {
  return http.put(`/api/settings/${key}`, value)
}

export function batchUpdateSettings(data: Record<string, unknown>) {
  return http.put('/api/settings', data)
}

export function updateSettings(data: Partial<Settings>) {
  return http.put('/api/settings', data)
}
