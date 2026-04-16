<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">用户管理</h2>
      <button @click="openCreate" class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700">添加用户</button>
    </div>

    <div class="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-gray-50 text-gray-600">
          <tr>
            <th class="px-4 py-3 text-left">ID</th>
            <th class="px-4 py-3 text-left">用户名</th>
            <th class="px-4 py-3 text-left">显示名</th>
            <th class="px-4 py-3 text-left">角色</th>
            <th class="px-4 py-3 text-left">状态</th>
            <th class="px-4 py-3 text-left">创建时间</th>
            <th class="px-4 py-3 text-right">操作</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-100">
          <tr v-for="u in users" :key="u.id" class="hover:bg-gray-50">
            <td class="px-4 py-3">{{ u.id }}</td>
            <td class="px-4 py-3 font-medium">{{ u.username }}</td>
            <td class="px-4 py-3">{{ u.display_name || '-' }}</td>
            <td class="px-4 py-3">
              <span :class="u.role === 'admin' ? 'bg-purple-100 text-purple-700' : 'bg-gray-100 text-gray-600'" class="px-2 py-0.5 rounded text-xs">{{ u.role === 'admin' ? '管理员' : '用户' }}</span>
            </td>
            <td class="px-4 py-3">
              <span :class="u.is_active ? 'text-green-600' : 'text-red-500'">{{ u.is_active ? '启用' : '禁用' }}</span>
            </td>
            <td class="px-4 py-3 text-gray-500">{{ u.created_at?.slice(0, 10) || '-' }}</td>
            <td class="px-4 py-3 text-right space-x-2">
              <button @click="toggleActive(u)" :class="u.is_active ? 'text-orange-600 hover:text-orange-700' : 'text-green-600 hover:text-green-700'" class="text-xs">{{ u.is_active ? '禁用' : '启用' }}</button>
              <button @click="openResetPassword(u)" class="text-xs text-blue-600 hover:text-blue-700">重置密码</button>
              <button @click="handleDelete(u)" class="text-xs text-red-600 hover:text-red-700">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="showModal" class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center" @click.self="showModal = false">
      <div class="bg-white rounded-xl shadow-xl p-6 w-full max-w-md">
        <h3 class="text-lg font-semibold mb-4">{{ isCreate ? '添加用户' : '重置密码' }}</h3>
        <template v-if="isCreate">
          <div class="space-y-3">
            <div>
              <label class="block text-sm text-gray-600 mb-1">用户名</label>
              <input v-model="form.username" class="w-full px-3 py-2 border rounded-lg text-sm" />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">密码</label>
              <input v-model="form.password" type="password" class="w-full px-3 py-2 border rounded-lg text-sm" placeholder="至少6位" />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">显示名</label>
              <input v-model="form.display_name" class="w-full px-3 py-2 border rounded-lg text-sm" />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">角色</label>
              <select v-model="form.role" class="w-full px-3 py-2 border rounded-lg text-sm">
                <option value="user">普通用户</option>
                <option value="admin">管理员</option>
              </select>
            </div>
          </div>
        </template>
        <template v-else>
          <p class="text-sm text-gray-600 mb-3">为用户 <strong>{{ editTarget?.username }}</strong> 设置新密码：</p>
          <input v-model="form.password" type="password" class="w-full px-3 py-2 border rounded-lg text-sm" placeholder="至少6位" />
        </template>
        <div v-if="modalError" class="mt-2 text-sm text-red-600">{{ modalError }}</div>
        <div class="flex justify-end gap-3 mt-5">
          <button @click="showModal = false" class="px-4 py-2 text-sm border rounded-lg hover:bg-gray-50">取消</button>
          <button @click="handleModalSubmit" :disabled="modalLoading" class="px-4 py-2 text-sm bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50">
            {{ modalLoading ? '处理中...' : '确认' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { listUsers, createUser, updateUser, deleteUser, resetPassword, type AdminUser } from '../api/admin'
import { useToast } from '../composables/toast'

const toast = useToast()
const users = ref<AdminUser[]>([])
const showModal = ref(false)
const isCreate = ref(true)
const editTarget = ref<AdminUser | null>(null)
const modalError = ref('')
const modalLoading = ref(false)
const form = ref({ username: '', password: '', display_name: '', role: 'user' })

async function load() {
  try {
    const res = await listUsers()
    users.value = (res as any).data || res
  } catch (e: any) {
    toast.show(e.message || '加载失败', 'error')
  }
}

function openCreate() {
  isCreate.value = true
  editTarget.value = null
  form.value = { username: '', password: '', display_name: '', role: 'user' }
  modalError.value = ''
  showModal.value = true
}

function openResetPassword(u: AdminUser) {
  isCreate.value = false
  editTarget.value = u
  form.value.password = ''
  modalError.value = ''
  showModal.value = true
}

async function handleModalSubmit() {
  modalError.value = ''
  if (isCreate.value) {
    if (!form.value.username || !form.value.password) {
      modalError.value = '用户名和密码不能为空'
      return
    }
    if (form.value.password.length < 6) {
      modalError.value = '密码至少6位'
      return
    }
  } else {
    if (!form.value.password || form.value.password.length < 6) {
      modalError.value = '新密码至少6位'
      return
    }
  }
  modalLoading.value = true
  try {
    if (isCreate.value) {
      await createUser(form.value)
      toast.show('用户创建成功', 'success')
    } else if (editTarget.value) {
      await resetPassword(editTarget.value.id, form.value.password)
      toast.show('密码已重置', 'success')
    }
    showModal.value = false
    await load()
  } catch (e: any) {
    modalError.value = e.message || '操作失败'
  } finally {
    modalLoading.value = false
  }
}

async function toggleActive(u: AdminUser) {
  try {
    await updateUser(u.id, { is_active: !u.is_active })
    toast.show(u.is_active ? '已禁用' : '已启用', 'success')
    await load()
  } catch (e: any) {
    toast.show(e.message || '操作失败', 'error')
  }
}

async function handleDelete(u: AdminUser) {
  try {
    await deleteUser(u.id)
    toast.show('已删除', 'success')
    await load()
  } catch (e: any) {
    toast.show(e.message || '删除失败', 'error')
  }
}

onMounted(load)
</script>
