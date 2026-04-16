<template>
  <header class="bg-white border-b border-gray-200 h-16 flex items-center justify-between px-6 fixed top-0 left-0 right-0 z-40">
    <div class="flex items-center gap-4">
      <button
        @click="$emit('toggle-sidebar')"
        class="lg:hidden p-2 rounded-lg hover:bg-gray-100 transition-colors"
      >
        <svg class="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>
      <h1 class="text-lg font-semibold text-gray-800">职位筛选管理系统</h1>
    </div>
    <div class="flex items-center gap-4">
      <router-link v-if="isAdmin" to="/admin/users" class="text-sm text-primary-600 hover:text-primary-700 transition-colors mr-3">用户管理</router-link>
      <span class="text-sm text-gray-500">{{ username }}</span>
      <button
        @click="handleLogout"
        class="text-sm text-gray-600 hover:text-red-600 transition-colors"
      >
        退出登录
      </button>
    </div>
  </header>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { computed } from 'vue'
import { useAuth } from '../composables/useAuth'
import { logout as apiLogout } from '../api/auth'

const router = useRouter()
const { userInfo, isAdmin, clearUser } = useAuth()
const username = computed(() => userInfo.value?.display_name || userInfo.value?.username || '用户')

async function handleLogout() {
  try { await apiLogout() } catch { /* */ }
  clearUser()
  router.push('/login')
}

defineEmits<{ 'toggle-sidebar': [] }>()
</script>
