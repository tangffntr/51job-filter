import { ref, computed } from 'vue'

const userInfo = ref<{
  id: number
  username: string
  display_name: string
  role: string
  must_change_password: boolean
} | null>(null)

export function useAuth() {
  function loadFromStorage() {
    const raw = localStorage.getItem('user_info')
    if (raw) {
      try { userInfo.value = JSON.parse(raw) } catch { userInfo.value = null }
    }
    const token = localStorage.getItem('token')
    if (token && !userInfo.value) {
      try {
        const parts = token.split('.')
        if (parts.length === 3) {
          const payload = JSON.parse(atob(parts[1]))
          userInfo.value = {
            id: payload.sub,
            username: payload.username,
            display_name: payload.username,
            role: payload.role,
            must_change_password: false,
          }
        }
      } catch { /* ignore */ }
    }
  }

  function setUser(data: { id: number; username: string; display_name: string; role: string; must_change_password: boolean }) {
    userInfo.value = data
    localStorage.setItem('user_info', JSON.stringify(data))
  }

  function clearUser() {
    userInfo.value = null
    localStorage.removeItem('user_info')
    localStorage.removeItem('token')
    localStorage.removeItem('username')
  }

  const isLoggedIn = computed(() => !!userInfo.value)
  const isAdmin = computed(() => userInfo.value?.role === 'admin')
  const mustChangePassword = computed(() => userInfo.value?.must_change_password === true)

  loadFromStorage()

  return { userInfo, isLoggedIn, isAdmin, mustChangePassword, setUser, clearUser, loadFromStorage }
}
