<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <h2 class="text-xl font-bold text-gray-800">职位管理</h2>
      <div class="flex items-center gap-3">
        <router-link to="/settings/scoring" class="text-sm text-purple-600 hover:text-purple-700 font-medium">强制规则配置 →</router-link>
        <span class="text-sm text-gray-500">共 {{ jobs.length }} 个职位</span>
      </div>
    </div>

    <div class="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div v-if="loading" class="flex justify-center py-20">
        <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      </div>

      <div v-else-if="jobs.length === 0" class="text-center py-20 text-gray-400">
        <p>暂无职位数据，请先通过 Chrome 扩展采集岗位</p>
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="bg-gray-50 border-b border-gray-100">
              <th class="py-3 px-4 text-left text-gray-500 font-medium">职位名称</th>
              <th class="py-3 px-4 text-left text-gray-500 font-medium hidden md:table-cell">公司</th>
              <th class="py-3 px-4 text-left text-gray-500 font-medium hidden lg:table-cell">地点</th>
              <th class="py-3 px-4 text-left text-gray-500 font-medium hidden lg:table-cell">薪资</th>
              <th class="py-3 px-4 text-left text-gray-500 font-medium hidden lg:table-cell">福利</th>
              <th class="py-3 px-4 text-center text-gray-500 font-medium">简历数</th>
              <th class="py-3 px-4 text-center text-gray-500 font-medium">匹配数</th>
              <th class="py-3 px-4 text-center text-gray-500 font-medium hidden lg:table-cell">创建时间</th>
              <th class="py-3 px-4 text-center text-gray-500 font-medium">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="job in jobs" :key="job.id" class="border-b border-gray-50 hover:bg-gray-50 transition-colors">
              <td class="py-3 px-4 font-medium text-gray-800 max-w-[200px] truncate" :title="job.job_name">{{ job.job_name }}</td>
              <td class="py-3 px-4 text-gray-500 truncate max-w-[150px] hidden md:table-cell">{{ job.co_name || '-' }}</td>
              <td class="py-3 px-4 text-gray-500 hidden lg:table-cell">{{ job.work_area || '-' }}</td>
              <td class="py-3 px-4 text-gray-500 hidden lg:table-cell">{{ job.new_salary || '-' }}</td>
              <td class="py-3 px-4 text-gray-500 hidden lg:table-cell">{{ job.job_welfare || '-' }}</td>
              <td class="py-3 px-4 text-center text-gray-600">{{ job.resume_count || 0 }}</td>
              <td class="py-3 px-4 text-center text-primary-600 font-medium">{{ job.matched_count || 0 }}</td>
              <td class="py-3 px-4 text-center text-gray-500 hidden lg:table-cell">{{ formatDate(job.created_at) }}</td>
              <td class="py-3 px-4 text-center">
                <button @click="handleViewDetail(job)" class="text-primary-600 hover:text-primary-700 text-xs font-medium mr-2">详情</button>
                <button @click="handleDelete(job.id)" class="text-red-500 hover:text-red-600 text-xs font-medium">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <JobDetailModal
      :visible="showDetail"
      :job-id="selectedJobId"
      @close="showDetail = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getJobs, deleteJob } from '../api/jobs'
import { useToast } from '../composables/toast'
import type { BackendJob } from '../api/jobs'
import JobDetailModal from '../components/JobDetailModal.vue'

const jobs = ref<BackendJob[]>([])
const loading = ref(true)
const showDetail = ref(false)
const selectedJobId = ref<number | null>(null)
const toast = useToast()

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

function handleViewDetail(job: BackendJob) {
  selectedJobId.value = job.id
  showDetail.value = true
}

async function loadData() {
  loading.value = true
  try {
    const response = await getJobs()
    jobs.value = response.data || []
  } catch (e: any) {
    console.error('Failed to load jobs:', e)
  } finally {
    loading.value = false
  }
}

async function handleDelete(id: number) {
  if (!confirm('确定要删除此职位吗？关联的简历数据也会被删除。')) return
  try {
    await deleteJob(id)
    toast.show('已删除', 'success')
    loadData()
  } catch (e: any) {
    toast.show(e.message || '删除失败', 'error')
  }
}

onMounted(loadData)
</script>
