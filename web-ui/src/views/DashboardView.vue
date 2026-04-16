<template>
  <div class="space-y-6">
    <h2 class="text-xl font-bold text-gray-800">数据概览</h2>

    <div v-if="loading" class="flex justify-center py-20">
      <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
    </div>

    <template v-else>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="stat in statsCards"
          :key="stat.label"
          class="bg-white rounded-xl shadow-sm p-5 border border-gray-100"
        >
          <div class="flex items-center justify-between">
            <div>
              <p class="text-sm text-gray-500">{{ stat.label }}</p>
              <p class="text-2xl font-bold text-gray-800 mt-1">{{ stat.value }}</p>
            </div>
            <div :class="['p-3 rounded-lg', stat.bgColor]">
              <svg class="w-6 h-6" :class="stat.iconColor" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" :d="stat.icon" />
              </svg>
            </div>
          </div>
          <p v-if="stat.subText" class="text-xs text-gray-400 mt-2">{{ stat.subText }}</p>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div class="bg-white rounded-xl shadow-sm p-5 border border-gray-100">
          <h3 class="text-base font-semibold text-gray-800 mb-4">等级分布</h3>
          <div class="flex gap-2 mb-4">
            <button
              v-for="tab in ['system', 'ai'] as const"
              :key="tab"
              @click="gradeTab = tab"
              :class="['px-3 py-1 rounded-lg text-sm font-medium transition-colors', gradeTab === tab ? 'bg-primary-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200']"
            >
              {{ tab === 'system' ? '系统评分' : 'AI评分' }}
            </button>
          </div>
          <div v-if="currentGradeDist.length === 0" class="text-center py-10 text-gray-400">暂无数据</div>
          <div v-else class="space-y-3">
            <div v-for="item in currentGradeDist" :key="item.grade" class="flex items-center gap-3">
              <span class="w-8 text-center font-bold text-sm">{{ item.grade }}</span>
              <div class="flex-1 bg-gray-100 rounded-full h-6 overflow-hidden">
                <div
                  :class="['h-full rounded-full transition-all duration-500 flex items-center justify-end pr-2', gradeBarColor(item.grade)]"
                  :style="{ width: `${item.percent}%` }"
                >
                  <span class="text-xs font-medium text-white">{{ item.count }}</span>
                </div>
              </div>
              <span class="text-xs text-gray-400 w-10 text-right">{{ item.percent }}%</span>
            </div>
          </div>
        </div>

        <div class="bg-white rounded-xl shadow-sm p-5 border border-gray-100">
          <h3 class="text-base font-semibold text-gray-800 mb-4">热门职位</h3>
          <div v-if="topJobs.length === 0" class="text-center py-10 text-gray-400">暂无数据</div>
          <div v-else class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b border-gray-100">
                  <th class="text-left py-2 px-2 text-gray-500 font-medium">职位名称</th>
                  <th class="text-center py-2 px-2 text-gray-500 font-medium">简历</th>
                  <th class="text-center py-2 px-2 text-gray-500 font-medium">系统匹配</th>
                  <th class="text-center py-2 px-2 text-gray-500 font-medium">AI匹配</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="job in topJobs" :key="job.job_id || job.job_name" class="border-b border-gray-50 hover:bg-gray-50">
                  <td class="py-2 px-2 text-gray-700 truncate max-w-[160px]">{{ job.job_name }}</td>
                  <td class="py-2 px-2 text-center text-gray-600">{{ job.resume_count }}</td>
                  <td class="py-2 px-2 text-center text-green-600 font-medium">{{ job.matched_count }}</td>
                  <td class="py-2 px-2 text-center text-amber-600 font-medium">{{ job.ai_matched_count }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getDashboardStats } from '../api/dashboard'
import type { DashboardStats } from '../types'

const loading = ref(true)
const stats = ref<DashboardStats | null>(null)
const gradeTab = ref<'system' | 'ai'>('system')

function buildDist(dist: Record<string, number> | undefined) {
  if (!dist) return []
  const total = Object.values(dist).reduce((a, b) => a + b, 0)
  if (total === 0) return []
  return ['S', 'A', 'B', 'C', 'D']
    .filter((g) => (dist[g] || 0) > 0)
    .map((grade) => ({
      grade,
      count: dist[grade],
      percent: Math.round((dist[grade] / total) * 100),
    }))
}

const currentGradeDist = computed(() => {
  if (!stats.value) return []
  return gradeTab.value === 'system'
    ? buildDist(stats.value.sys_grade_distribution)
    : buildDist(stats.value.ai_grade_distribution)
})

const topJobs = computed(() => stats.value?.top_jobs || [])

const statsCards = computed(() => {
  if (!stats.value) return []
  const s = stats.value
  return [
    { label: '简历总数', value: s.total_resumes, subText: `今日新增: ${s.today_resumes}`, icon: 'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z', bgColor: 'bg-blue-50', iconColor: 'text-blue-600' },
    { label: '职位总数', value: s.total_jobs, subText: `今日新增: ${s.today_jobs}`, icon: 'M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z', bgColor: 'bg-green-50', iconColor: 'text-green-600' },
    { label: '招呼总数', value: s.total_greetings, subText: `今日新增: ${s.today_greetings}`, icon: 'M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z', bgColor: 'bg-purple-50', iconColor: 'text-purple-600' },
    { label: 'AI 评分数', value: s.ai_scored, subText: `覆盖率: ${s.total_resumes > 0 ? Math.round((s.ai_scored / s.total_resumes) * 100) : 0}%`, icon: 'M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z', bgColor: 'bg-amber-50', iconColor: 'text-amber-600' },
    { label: '系统平均分', value: s.sys_avg_score, subText: `系统匹配(B级以上): ${s.sys_matched}`, icon: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z', bgColor: 'bg-cyan-50', iconColor: 'text-cyan-600' },
    { label: 'AI平均分', value: s.ai_avg_score, subText: `AI匹配(B级以上): ${s.ai_matched}`, icon: 'M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z', bgColor: 'bg-rose-50', iconColor: 'text-rose-600' },
  ]
})

function gradeBarColor(grade: string) {
  const map: Record<string, string> = { S: 'bg-emerald-500', A: 'bg-green-400', B: 'bg-yellow-400', C: 'bg-orange-400', D: 'bg-red-500' }
  return map[grade] || 'bg-gray-400'
}

async function loadData() {
  loading.value = true
  try {
    stats.value = await getDashboardStats()
  } catch (e: any) {
    console.error('Failed to load dashboard stats:', e)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>
