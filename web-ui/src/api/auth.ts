import { http } from '../lib/http'

export function login(username: string, password: string) {
  return http.post<{ code: number; message: string; data: {
    token: string
    user: { id: number; username: string; display_name: string; role: string; must_change_password: boolean }
  } }>('/api/auth/login', { username, password })
}

export function logout() {
  return http.post('/api/auth/logout')
}

export function getAuthStatus() {
  return http.get<{ code: number; data: { authenticated: boolean; username?: string; role?: string } }>('/api/auth/status')
}

export function changePassword(old_password: string, new_password: string) {
  return http.put('/api/auth/password', { old_password, new_password })
}
