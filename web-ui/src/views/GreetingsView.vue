<template>
  <div class="space-y-6">
    <h2 class="text-xl font-bold text-gray-800">招呼管理</h2>

    <div class="flex gap-2 border-b border-gray-200 pb-0">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        @click="activeTab = tab.key"
        :class="[
          'px-4 py-2.5 text-sm font-medium border-b-2 -mb-px transition-colors',
          activeTab === tab.key
            ? 'border-primary-600 text-primary-600'
            : 'border-transparent text-gray-500 hover:text-gray-700',
        ]"
      >
        {{ tab.label }}
      </button>
    </div>

    <div v-if="activeTab === 'templates'">
      <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6 space-y-6">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">默认招呼语</label>
          <textarea
            v-model="templates.default"
            rows="4"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none resize-none"
            placeholder="请输入默认招呼语..."
          ></textarea>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div class="border border-gray-200 rounded-lg overflow-hidden">
            <div class="bg-gray-50 px-4 py-2 text-sm font-medium text-gray-700 border-b border-gray-200">岗位列表</div>
            <div class="max-h-80 overflow-y-auto">
              <div
                v-for="job in jobs"
                :key="job.job_id"
                @click="selectedJobId = job.job_id"
                :class="[
                  'px-4 py-2.5 text-sm cursor-pointer border-b border-gray-50 transition-colors',
                  selectedJobId === job.job_id ? 'bg-primary-50 text-primary-700 font-medium' : 'text-gray-600 hover:bg-gray-50',
                ]"
              >
                {{ job.job_name }}
                <span v-if="templates.by_job?.[job.job_id]" class="ml-1 text-xs text-primary-500">✎</span>
              </div>
              <div v-if="jobs.length === 0" class="px-4 py-6 text-center text-sm text-gray-400">暂无岗位</div>
            </div>
          </div>

          <div class="lg:col-span-2">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              {{ selectedJobName ? `${selectedJobName} 专属招呼语` : '请选择岗位' }}
            </label>
            <textarea
              v-if="selectedJobId"
              v-model="jobTemplate"
              rows="4"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none resize-none"
              :placeholder="`留空则使用默认招呼语`"
            ></textarea>
            <p v-else class="text-sm text-gray-400 py-8 text-center border border-dashed border-gray-300 rounded-lg">从左侧选择一个岗位来编辑专属招呼语</p>
          </div>
        </div>

        <div class="flex justify-end gap-3">
          <button
            @click="saveTemplates"
            :disabled="savingTemplates"
            class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            {{ savingTemplates ? '保存中...' : '保存配置' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="activeTab === 'queue'">
      <div class="flex gap-2 mb-4">
        <button
          v-for="st in statusTabs"
          :key="st.value"
          @click="queueFilter = st.value; currentPage = 1; loadQueue()"
          :class="[
            'px-3 py-1.5 text-sm rounded-lg transition-colors',
            queueFilter === st.value ? 'bg-primary-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200',
          ]"
        >
          {{ st.label }}
          <span v-if="st.value && queueStatusCounts[st.value]" class="ml-1 text-xs opacity-75">({{ queueStatusCounts[st.value] }})</span>
        </button>
      </div>

      <div class="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div v-if="queueLoading" class="flex justify-center py-20">
          <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
        </div>

        <div v-else-if="queueItems.length === 0" class="text-center py-20 text-gray-400">
          <p>暂无队列数据</p>
        </div>

        <div v-else class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="bg-gray-50 border-b border-gray-100">
                <th class="py-3 px-4 text-left text-gray-500 font-medium">姓名</th>
                <th class="py-3 px-4 text-left text-gray-500 font-medium">岗位</th>
                <th class="py-3 px-4 text-left text-gray-500 font-medium">招呼语</th>
                <th class="py-3 px-4 text-center text-gray-500 font-medium">状态</th>
                <th class="py-3 px-4 text-left text-gray-500 font-medium">错误信息</th>
                <th class="py-3 px-4 text-left text-gray-500 font-medium">时间</th>
                <th class="py-3 px-4 text-center text-gray-500 font-medium">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in queueItems" :key="item.id" class="border-b border-gray-50 hover:bg-gray-50 transition-colors">
                <td class="py-3 px-4 font-medium text-gray-800">{{ item.user_name || '-' }}</td>
                <td class="py-3 px-4 text-gray-600 truncate max-w-[150px]">{{ item.job_name || '-' }}</td>
                <td class="py-3 px-4 text-gray-600 max-w-[200px] truncate" :title="item.message">{{ truncate(item.message, 30) }}</td>
                <td class="py-3 px-4 text-center">
                  <span :class="['px-2 py-0.5 rounded-full text-xs font-medium', queueStatusClass(item.status)]">
                    {{ queueStatusLabel(item.status) }}
                  </span>
                </td>
                <td class="py-3 px-4 text-gray-500 text-xs max-w-[200px] truncate" :title="item.error_msg">{{ item.error_msg || '-' }}</td>
                <td class="py-3 px-4 text-gray-500 text-xs whitespace-nowrap">{{ formatDateTime(item.greeting_time || item.created_at) }}</td>
                <td class="py-3 px-4 text-center">
                  <button @click="handleDeleteQueueItem(item.id)" class="text-red-500 hover:text-red-600 text-xs font-medium">删除</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="px-4 py-3 border-t border-gray-100 flex items-center justify-between">
          <div>
            <button
              v-if="queueFilter === 'success' || queueFilter === 'failed' || !queueFilter"
              @click="handleClearQueue"
              class="text-xs text-gray-500 hover:text-red-600 transition-colors"
            >
              清空{{ queueFilter === 'success' ? '已完成' : queueFilter === 'failed' ? '失败' : '已完成和失败' }}
            </button>
          </div>
          <div v-if="totalPages > 1">
            <Pagination
              v-model:currentPage="currentPage"
              :total-pages="totalPages"
              :total="queueTotal"
              @update:current-page="loadQueue"
            />
          </div>
        </div>
      </div>
    </div>

    <div v-if="activeTab === 'auto_chat'">
      <div class="flex gap-4" style="height: calc(100vh - 12rem)">
        <div class="w-[480px] flex-shrink-0 bg-white rounded-xl shadow-sm border border-gray-100 flex flex-col overflow-hidden">
          <div class="p-4 pb-0 space-y-3 flex-shrink-0">
            <div class="flex items-center justify-between">
              <h3 class="text-sm font-semibold text-gray-800">自动聊天配置</h3>
              <label class="flex items-center gap-2 cursor-pointer">
                <span class="text-xs text-gray-500">{{ chatConfig.enabled ? '已启用' : '未启用' }}</span>
                <input type="checkbox" v-model="chatConfig.enabled" class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500" />
              </label>
            </div>

            <div>
              <label class="block text-xs font-medium text-gray-600 mb-1">聊天目标</label>
              <div class="flex gap-2">
                <input v-model="chatConfig.chat_goal" type="text" class="flex-1 px-2.5 py-1.5 border border-gray-300 rounded-lg text-xs focus:ring-2 focus:ring-primary-500 outline-none" placeholder="例如：引导确认面试时间" />
                <button @click="optimizePrompt" :disabled="optimizing || !chatConfig.chat_goal" class="px-2.5 py-1.5 text-xs bg-purple-50 text-purple-700 border border-purple-200 rounded-lg hover:bg-purple-100 transition-colors disabled:opacity-40 whitespace-nowrap">
                  {{ optimizing ? '优化中...' : '智能优化' }}
                </button>
              </div>
            </div>
          </div>

          <div class="px-4 pt-3 flex-1 min-h-0 flex flex-col">
            <div class="flex items-center justify-between mb-1">
              <label class="text-xs font-medium text-gray-600">提示词模板</label>
              <p class="text-[10px] text-gray-400">{hr_name} {company} {chat_goal} {job_name} {user_name} {chat_history} 等</p>
            </div>
            <textarea v-model="chatConfig.prompt_template" class="flex-1 min-h-0 w-full px-2.5 py-1.5 border border-gray-300 rounded-lg text-xs font-mono focus:ring-2 focus:ring-primary-500 outline-none resize-none"></textarea>
          </div>

          <div class="px-4 pt-3 flex-shrink-0">
            <label class="block text-xs font-medium text-gray-600 mb-1">测试用户</label>
            <div class="flex gap-1.5 mb-1.5">
              <input v-model="newTestUserId" type="text" class="flex-1 px-2.5 py-1 border border-gray-300 rounded-lg text-xs focus:ring-2 focus:ring-primary-500 outline-none" placeholder="输入用户ID" @keydown.enter="addTestUserId" />
              <button @click="addTestUserId" class="px-2.5 py-1 text-xs bg-gray-100 text-gray-600 rounded-lg hover:bg-gray-200 transition-colors">添加</button>
            </div>
            <div class="flex flex-wrap gap-1.5">
              <span v-for="(id, idx) in chatConfig.test_user_ids" :key="idx" class="inline-flex items-center gap-1 px-2 py-0.5 bg-gray-100 rounded-full text-xs text-gray-700">
                {{ id }}
                <button @click="removeTestUser(idx)" class="text-gray-400 hover:text-red-500">&times;</button>
              </span>
              <span v-if="!chatConfig.test_user_ids?.length" class="text-xs text-gray-400">添加测试用户后在右侧聊天</span>
            </div>
          </div>

          <div class="flex gap-2 p-4 pt-3 flex-shrink-0">
            <button @click="resetChatConfig" class="flex-1 px-3 py-1.5 border border-gray-300 text-xs rounded-lg text-gray-600 hover:bg-gray-50 transition-colors">恢复默认</button>
            <button @click="saveChatConfig" :disabled="savingChatConfig" class="flex-1 px-3 py-1.5 bg-primary-600 text-white text-xs rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50">
              {{ savingChatConfig ? '保存中...' : '保存配置' }}
            </button>
          </div>
        </div>

        <div class="flex-1 flex bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div class="w-40 flex-shrink-0 border-r border-gray-200 flex flex-col">
            <div class="px-3 py-2.5 border-b border-gray-100 bg-gray-50">
              <span class="text-xs font-medium text-gray-600">聊天列表</span>
            </div>
            <div class="flex-1 overflow-y-auto">
              <button
                v-for="uid in chatConfig.test_user_ids"
                :key="uid"
                @click="selectChatUser(uid)"
                :class="['w-full text-left px-3 py-2.5 border-b border-gray-50 text-xs transition-colors', activeChatUser === uid ? 'bg-primary-50 text-primary-700 font-medium' : 'text-gray-600 hover:bg-gray-50']"
              >
                <div class="truncate">{{ uid }}</div>
                <div v-if="chatHistories[uid]?.length" class="text-[10px] text-gray-400 mt-0.5">{{ chatHistories[uid].length }}条消息</div>
              </button>
              <div v-if="!chatConfig.test_user_ids?.length" class="px-3 py-6 text-center text-xs text-gray-400">
                请先在左侧添加测试用户
              </div>
            </div>
          </div>

          <div class="flex-1 flex flex-col min-w-0">
            <template v-if="activeChatUser">
              <div class="px-4 py-2.5 border-b border-gray-100 bg-gray-50 flex items-center justify-between">
                <div>
                  <span class="text-xs font-medium text-gray-700">{{ activeChatUser }}</span>
                  <span class="text-[10px] text-gray-400 ml-2">{{ chatHistories[activeChatUser]?.length || 0 }}条消息</span>
                </div>
                <div class="flex gap-1.5">
                  <button @click="clearChatHistory" class="px-2 py-1 text-[10px] text-gray-500 hover:text-red-600 transition-colors">清空聊天</button>
                  <button @click="showAddMessage = true" class="px-2 py-1 text-[10px] bg-gray-100 text-gray-600 rounded hover:bg-gray-200 transition-colors">添加模拟消息</button>
                </div>
              </div>

              <div class="flex-1 overflow-y-auto p-4 space-y-3" ref="chatContainer">
                <div v-if="!chatHistories[activeChatUser]?.length" class="flex items-center justify-center h-full text-xs text-gray-400">
                  暂无聊天记录，点击「添加模拟消息」或直接发送消息开始
                </div>
                <template v-for="(msg, idx) in (chatHistories[activeChatUser] || [])" :key="idx">
                  <div v-if="msg.role === 'hr'" class="flex justify-end">
                    <div class="max-w-[70%] px-3 py-2 bg-primary-600 text-white text-xs rounded-2xl rounded-br-sm whitespace-pre-wrap">{{ msg.content }}</div>
                  </div>
                  <div v-else class="flex justify-start">
                    <div class="max-w-[70%] px-3 py-2 bg-gray-100 text-gray-800 text-xs rounded-2xl rounded-bl-sm whitespace-pre-wrap">{{ msg.content }}</div>
                  </div>
                </template>
                <div v-if="generatingReply" class="flex justify-end">
                  <div class="px-3 py-2 bg-primary-100 text-primary-700 text-xs rounded-2xl rounded-br-sm animate-pulse">AI 正在生成回复...</div>
                </div>
              </div>

              <div class="px-4 py-3 border-t border-gray-100">
                <div class="flex gap-2">
                  <input
                    v-model="chatInput"
                    type="text"
                    class="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 outline-none"
                    placeholder="输入HR消息发送，或切换角色模拟候选人回复..."
                    @keydown.enter="sendChatMessage"
                  />
                  <button @click="sendChatMessage" :disabled="!chatInput.trim() || generatingReply" class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-40">
                    发送
                  </button>
                  <button @click="generateAIReply" :disabled="generatingReply" class="px-3 py-2 text-xs bg-purple-50 text-purple-700 border border-purple-200 rounded-lg hover:bg-purple-100 transition-colors disabled:opacity-40 whitespace-nowrap" title="AI生成下一条HR回复">
                    AI回复
                  </button>
                </div>
                <div class="flex items-center gap-3 mt-1.5">
                  <label class="flex items-center gap-1 cursor-pointer">
                    <input type="radio" v-model="chatRole" value="hr" class="text-primary-600" />
                    <span class="text-[10px] text-gray-500">作为HR发送</span>
                  </label>
                  <label class="flex items-center gap-1 cursor-pointer">
                    <input type="radio" v-model="chatRole" value="candidate" class="text-primary-600" />
                    <span class="text-[10px] text-gray-500">模拟候选人回复</span>
                  </label>
                </div>
              </div>
            </template>

            <div v-else class="flex items-center justify-center h-full text-xs text-gray-400">
              <div class="text-center">
                <svg class="w-10 h-10 mx-auto mb-2 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
                选择左侧用户开始聊天
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-if="showAddMessage" class="fixed inset-0 bg-black/30 z-50 flex items-center justify-center" @click.self="showAddMessage = false">
        <div class="bg-white rounded-xl shadow-xl w-[420px] p-5 space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-semibold text-gray-800">添加模拟聊天消息</h3>
            <button @click="showAddMessage = false" class="text-gray-400 hover:text-gray-600">&times;</button>
          </div>
          <div class="flex gap-3">
            <label class="flex items-center gap-1.5 cursor-pointer">
              <input type="radio" v-model="addMsgRole" value="hr" class="text-primary-600" />
              <span class="text-xs text-gray-600">HR发送</span>
            </label>
            <label class="flex items-center gap-1.5 cursor-pointer">
              <input type="radio" v-model="addMsgRole" value="candidate" class="text-primary-600" />
              <span class="text-xs text-gray-600">候选人回复</span>
            </label>
          </div>
          <textarea v-model="addMsgContent" rows="4" class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 outline-none resize-none" placeholder="输入模拟消息内容"></textarea>
          <div class="flex justify-end gap-2">
            <button @click="showAddMessage = false" class="px-3 py-1.5 text-xs border border-gray-300 rounded-lg text-gray-600 hover:bg-gray-50">取消</button>
            <button @click="confirmAddMessage" :disabled="!addMsgContent.trim()" class="px-3 py-1.5 text-xs bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-40">添加</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch, nextTick } from 'vue'
import type { GreetingQueueItem, GreetingTemplates } from '../types'
import { getGreetingQueue, getGreetingTemplates, saveGreetingTemplates, deleteQueueItem, clearQueue, getAutoChatConfig, saveAutoChatConfig, autoChatGenerate, autoChatOptimizePrompt } from '../api/greetingQueue'
import type { AutoChatConfig } from '../api/greetingQueue'
import { useToast } from '../composables/toast'
import { getJobs } from '../api/jobs'
import Pagination from '../components/Pagination.vue'
import type { Job } from '../types'

const tabs = [
  { key: 'queue', label: '招呼队列' },
  { key: 'templates', label: '招呼语配置' },
  { key: 'auto_chat', label: '自动聊天' },
]

const activeTab = ref('queue')

const templates = ref<GreetingTemplates>({ default: '', by_job: {} })
const jobs = ref<Array<Job | any>>([])
const selectedJobId = ref('')
const savingTemplates = ref(false)
const toast = useToast()

const selectedJobName = computed(() => {
  if (!selectedJobId.value) return ''
  const job = jobs.value.find((j: any) => j.job_id === selectedJobId.value)
  return job?.job_name || ''
})

const jobTemplate = computed({
  get() {
    if (!selectedJobId.value) return ''
    return templates.value.by_job?.[selectedJobId.value] || ''
  },
  set(val: string) {
    if (!selectedJobId.value) return
    if (!templates.value.by_job) templates.value.by_job = {}
    if (val) {
      templates.value.by_job[selectedJobId.value] = val
    } else {
      delete templates.value.by_job[selectedJobId.value]
    }
  },
})

async function loadTemplates() {
  try {
    const data = await getGreetingTemplates()
    templates.value = data || { default: '', by_job: {} }
  } catch (e: any) {
    console.error('加载招呼语模板失败:', e)
  }
}

async function loadJobs() {
  try {
    const res = await getJobs()
    jobs.value = (res.data || []) as any
  } catch (e: any) {
    console.error('加载岗位失败:', e)
  }
}

async function saveTemplates() {
  savingTemplates.value = true
  try {
    await saveGreetingTemplates(templates.value)
    toast.show('招呼语配置已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    savingTemplates.value = false
  }
}

const queueItems = ref<GreetingQueueItem[]>([])
const queueLoading = ref(false)
const queueFilter = ref('')
const currentPage = ref(1)
const queueTotal = ref(0)
const pageSize = 20
const queueStatusCounts = ref<Record<string, number>>({})

const totalPages = computed(() => Math.ceil(queueTotal.value / pageSize))

const statusTabs = [
  { label: '全部', value: '' },
  { label: '待发送', value: 'pending' },
  { label: '发送中', value: 'sending' },
  { label: '成功', value: 'success' },
  { label: '失败', value: 'failed' },
]

function queueStatusClass(status: string) {
  const map: Record<string, string> = {
    pending: 'bg-yellow-100 text-yellow-700',
    sending: 'bg-blue-100 text-blue-700',
    success: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
  }
  return map[status] || 'bg-gray-100 text-gray-700'
}

function queueStatusLabel(status: string) {
  const map: Record<string, string> = {
    pending: '待发送',
    sending: '发送中',
    success: '成功',
    failed: '失败',
  }
  return map[status] || status
}

function truncate(str: string, len: number) {
  if (!str) return '-'
  return str.length > len ? str.slice(0, len) + '...' : str
}

function formatDateTime(dateStr: string | null) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

async function loadQueue() {
  queueLoading.value = true
  try {
    const data = await getGreetingQueue({
      status: queueFilter.value || undefined,
      page: currentPage.value,
      page_size: pageSize,
    })
    queueItems.value = data.items || []
    queueTotal.value = data.total || 0
    queueStatusCounts.value = data.status_counts || {}
  } catch (e: any) {
    console.error('加载队列失败:', e)
  } finally {
    queueLoading.value = false
  }
}

async function handleDeleteQueueItem(id: number) {
  if (!confirm('确认删除该条记录？')) return
  try {
    await deleteQueueItem(id)
    toast.show('已删除', 'success')
    loadQueue()
  } catch (e: any) {
    toast.show(e.message || '删除失败', 'error')
  }
}

async function handleClearQueue() {
  let status: string | undefined
  let label = ''
  if (queueFilter.value === 'success') {
    status = 'success'
    label = '已完成'
  } else if (queueFilter.value === 'failed') {
    status = 'failed'
    label = '失败'
  } else {
    label = '已完成和失败'
  }
  if (!confirm(`确认清空所有${label}的记录？`)) return
  try {
    const res = await clearQueue(status)
    toast.show(`已清空 ${(res.data as any)?.cleared ?? 0} 条记录`, 'success')
    loadQueue()
  } catch (e: any) {
    toast.show(e.message || '清空失败', 'error')
  }
}

watch(activeTab, (val) => {
  if (val === 'queue') loadQueue()
})

const DEFAULT_PROMPT_TEMPLATE = `你是一位真实的招聘HR，正在通过51job平台的聊天工具与候选人进行一对一沟通。

## 你的身份
- 你的名字: {hr_name}
- 你的公司: {company}
- 你是{company}的真实招聘人员，不是AI助手

## 聊天目标
{chat_goal}

## 招聘岗位
- 职位名称: {job_name}
- 岗位描述: {job_desc}

## 候选人信息
- 姓名: {user_name}
- 学历: {degree}
- 工作年限: {work_year}
- 最近公司: {recent_company}
- 最近职位: {recent_position}
- 技能: {skills}

## 聊天记录
{chat_history}

## 回复要求
请根据聊天记录和候选人信息，生成你（{hr_name}）的下一条回复。

### 对话策略
1. 第一条消息：称呼对方姓名，自报姓名和公司，说明岗位匹配点，询问是否方便沟通
2. 了解阶段：围绕候选人当前工作状况、离职原因、求职意向展开
3. 推进阶段：介绍岗位亮点（薪资、地点、发展），引导候选人表达兴趣
4. 收尾阶段：获取联系方式（手机/微信）或确认面试时间
5. 如果候选人明确拒绝或已读不回多次，礼貌结束

### 格式要求
- 直接输出你要发送的消息内容，不要加任何前缀、标注或解释
- 称呼对方时用「{user_name}先生」或「{user_name}女士」，如果不确定性别直接称呼姓名
- 自我介绍时用真实姓名「{hr_name}」和公司名「{company}」，不要用XX、[请填写]等占位符
- 回复控制在30-60字，简洁自然，像微信聊天一样
- 不要重复已经说过的内容
- 如果候选人回答很简短，要主动抛出新话题推进对话`

const chatConfig = ref<AutoChatConfig>({
  enabled: false,
  chat_goal: '了解候选人求职意向，引导候选人确认面试时间或进一步沟通',
  prompt_template: DEFAULT_PROMPT_TEMPLATE,
  test_user_ids: [],
})
const savingChatConfig = ref(false)
const newTestUserId = ref('')
const optimizing = ref(false)

const activeChatUser = ref('')
const chatHistories = reactive<Record<string, Array<{role: string; content: string}>>>({})
const chatInput = ref('')
const chatRole = ref<'hr' | 'candidate'>('hr')
const generatingReply = ref(false)
const chatContainer = ref<HTMLElement | null>(null)
const showAddMessage = ref(false)
const addMsgRole = ref<'hr' | 'candidate'>('candidate')
const addMsgContent = ref('')

function selectChatUser(uid: string) {
  activeChatUser.value = uid
  if (!chatHistories[uid]) chatHistories[uid] = []
  nextTick(() => scrollChatBottom())
}

function removeTestUser(idx: number) {
  const removed = chatConfig.value.test_user_ids?.[idx]
  chatConfig.value.test_user_ids?.splice(idx, 1)
  if (activeChatUser.value === removed) activeChatUser.value = ''
}

function scrollChatBottom() {
  if (chatContainer.value) chatContainer.value.scrollTop = chatContainer.value.scrollHeight
}

function sendChatMessage() {
  if (!chatInput.value.trim() || !activeChatUser.value) return
  const history = chatHistories[activeChatUser.value]
  if (!history) return
  history.push({ role: chatRole.value === 'hr' ? 'hr' : 'candidate', content: chatInput.value.trim() })
  chatInput.value = ''
  nextTick(() => scrollChatBottom())
}

function clearChatHistory() {
  if (!activeChatUser.value) return
  chatHistories[activeChatUser.value] = []
}

function confirmAddMessage() {
  if (!addMsgContent.value.trim() || !activeChatUser.value) return
  const history = chatHistories[activeChatUser.value]
  if (!history) return
  history.push({ role: addMsgRole.value === 'hr' ? 'hr' : 'candidate', content: addMsgContent.value.trim() })
  addMsgContent.value = ''
  showAddMessage.value = false
  nextTick(() => scrollChatBottom())
}

async function generateAIReply() {
  if (!activeChatUser.value || generatingReply.value) return
  generatingReply.value = true
  try {
    const history = chatHistories[activeChatUser.value] || []
    const apiHistory = history.map(m => ({
      role: m.role === 'hr' ? 'user' : 'assistant',
      content: m.content,
    }))
    const data = await autoChatGenerate(activeChatUser.value, apiHistory)
    if (data.success && data.reply) {
      history.push({ role: 'hr', content: data.reply })
      nextTick(() => scrollChatBottom())
    } else {
      toast.show(data.error || 'AI生成回复失败', 'error')
    }
  } catch (e: any) {
    toast.show(e.message || 'AI生成回复失败', 'error')
  } finally {
    generatingReply.value = false
  }
}

async function loadChatConfig() {
  try {
    const data = await getAutoChatConfig()
    if (data) chatConfig.value = { ...chatConfig.value, ...data }
  } catch (e: any) {
    console.error('加载自动聊天配置失败:', e)
  }
}

function addTestUserId() {
  const id = newTestUserId.value.trim()
  if (!id) return
  if (!chatConfig.value.test_user_ids) chatConfig.value.test_user_ids = []
  if (!chatConfig.value.test_user_ids.includes(id)) {
    chatConfig.value.test_user_ids.push(id)
  }
  newTestUserId.value = ''
}

function resetChatConfig() {
  chatConfig.value.prompt_template = DEFAULT_PROMPT_TEMPLATE
  chatConfig.value.chat_goal = '了解候选人求职意向，引导候选人确认面试时间或进一步沟通'
}

async function optimizePrompt() {
  if (!chatConfig.value.chat_goal) return
  optimizing.value = true
  try {
    const data = await autoChatOptimizePrompt(chatConfig.value.chat_goal)
    if (data.success && data.prompt_template) {
      chatConfig.value.prompt_template = data.prompt_template
      toast.show('提示词已根据聊天目标智能优化', 'success')
    } else {
      toast.show(data.error || '优化失败', 'error')
    }
  } catch (e: any) {
    toast.show(e.message || '优化失败', 'error')
  } finally {
    optimizing.value = false
  }
}

async function saveChatConfig() {
  savingChatConfig.value = true
  try {
    await saveAutoChatConfig(chatConfig.value)
    toast.show('自动聊天配置已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    savingChatConfig.value = false
  }
}

onMounted(() => {
  loadQueue()
  loadTemplates()
  loadJobs()
  loadChatConfig()
})
</script>
