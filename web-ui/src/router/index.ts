import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: () => import('../views/LoginView.vue') },
    { path: '/change-password', name: 'change-password', component: () => import('../views/ChangePasswordView.vue') },
    { path: '/', redirect: '/dashboard' },
    { path: '/dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue') },
    { path: '/resumes', name: 'resumes', component: () => import('../views/ResumesView.vue') },
    { path: '/jobs', name: 'jobs', component: () => import('../views/JobsView.vue') },
    { path: '/greetings', name: 'greetings', component: () => import('../views/GreetingsView.vue') },
    { path: '/settings', name: 'settings', component: () => import('../views/SettingsView.vue') },
    { path: '/settings/scoring', name: 'scoring-settings', component: () => import('../views/ScoringSettingsView.vue') },
    { path: '/admin/users', name: 'admin-users', component: () => import('../views/UserManagementView.vue') },
  ],
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  if (to.name !== 'login' && to.name !== 'change-password' && !token) {
    return { name: 'login' }
  }
  if (token && to.name === 'login') {
    return { name: 'dashboard' }
  }
  const { mustChangePassword } = useAuth()
  if (mustChangePassword.value && to.name !== 'change-password') {
    return { name: 'change-password', query: { forced: '1' } }
  }
  const rawUser = localStorage.getItem('user_info')
  if (to.name === 'admin-users' && rawUser) {
    try {
      const info = JSON.parse(rawUser)
      if (info.role !== 'admin') return { name: 'dashboard' }
    } catch { /* */ }
  }
})

export default router
