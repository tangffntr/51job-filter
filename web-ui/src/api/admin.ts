import { http } from '../lib/http'

export interface AdminUser {
  id: number
  username: string
  display_name: string
  role: string
  is_active: boolean
  must_change_password: boolean
  created_at: string | null
}

export function listUsers() {
  return http.get<{ code: number; data: AdminUser[] }>('/api/admin/users')
}

export function createUser(data: { username: string; password: string; display_name?: string; role?: string }) {
  return http.post<{ code: number; message: string; data: AdminUser }>('/api/admin/users', data)
}

export function updateUser(id: number, data: Record<string, unknown>) {
  return http.put<{ code: number; message: string }>(`/api/admin/users/${id}`, data)
}

export function deleteUser(id: number) {
  return http.delete<{ code: number; message: string }>(`/api/admin/users/${id}`)
}

export function resetPassword(id: number, new_password: string) {
  return http.put<{ code: number; message: string }>(`/api/admin/users/${id}/reset-password`, { new_password })
}
