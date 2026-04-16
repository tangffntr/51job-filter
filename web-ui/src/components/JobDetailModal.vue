<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="visible" class="fixed inset-0 z-50 flex items-center justify-center p-4">
        <div class="fixed inset-0 bg-black/50" @click="$emit('close')" />
        <div class="relative bg-white rounded-xl shadow-2xl w-full max-h-[90vh] overflow-hidden flex flex-col max-w-2xl">
          <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100 bg-gray-50/50">
            <div class="flex items-center gap-3">
              <h3 class="text-lg font-bold text-gray-800">岗位详情</h3>
              <span v-if="job?.term_type" class="px-2 py-0.5 rounded-full text-xs bg-blue-100 text-blue-700">{{ job.term_type }}</span>
              <span :class="['px-2 py-0.5 rounded-full text-xs font-bold', gradeColor]">{{ job?.job_status === '24' ? '招聘中' : job?.job_status || '-' }}</span>
            </div>
            <button @click="$emit('close')" class="p-1 rounded-lg hover:bg-gray-200 transition-colors">
              <svg class="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            <button @click="handleAiScore" :disabled="aiScoring" class="px-3 py-1.5 text-xs bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors disabled:opacity-50">
              {{ aiScoring ? '评分中...' : 'AI评分' }}
            </button>
          </div>

          <div v-if="loading" class="flex-1 flex items-center justify-center py-20">
            <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>

          <div v-else-if="job" class="flex-1 overflow-y-auto px-6 py-4 space-y-5">
            <section class="flex items-start gap-4">
              <div class="flex-1">
                <h4 class="text-xl font-bold text-gray-900">{{ job.job_name }}</h4>
                <p class="text-sm text-gray-500 mt-1">{{ job.co_name }}</p>
              </div>
            </section>

            <section v-if="job.new_salary" class="bg-gradient-to-r from-blue-50 to-primary-50 p-4 rounded-lg">
              <div class="flex items-center justify-between">
                <div>
                  <p class="text-xs text-blue-100">薪资范围</p>
                  <p class="text-2xl font-bold text-gray-900">{{ job.new_salary }}</p>
                </div>
                <div v-if="job.salary_factor" class="text-right">
                  <span class="text-sm text-gray-500">{{ job.salary_factor }}薪</span>
                </div>
              </div>
            </section>

            <section class="grid grid-cols-2 gap-3 text-sm">
              <div class="bg-gray-50 rounded-lg p-3">
                <p class="text-xs text-gray-400">学历要求</p>
                <p class="text-gray-800 font-medium">{{ job.degree_from || '不限' }}</p>
              </div>
              <div class="bg-gray-50 rounded-lg p-3">
                <p class="text-xs text-gray-400">经验要求</p>
                <p class="text-gray-800 font-medium">{{ job.work_year || '不限' }}</p>
              </div>
              <div class="bg-gray-50 rounded-lg p-3">
                <p class="text-xs text-gray-400">年龄要求</p>
                <p class="text-gray-800 font-medium">
                  <template v-if="job.age_from && job.age_to">{{ job.age_from }}-{{ job.age_to }}岁</template>
                  <template v-else>不限</template>
                </p>
              </div>
              <div class="bg-gray-50 rounded-lg p-3">
                <p class="text-xs text-gray-400">工作地点</p>
                <p class="text-gray-800 font-medium">{{ job.work_area || '-' }}</p>
              </div>
              <div v-if="job.work_address" class="bg-gray-50 rounded-lg p-3">
                <p class="text-xs text-gray-400">详细地址</p>
                <p class="text-gray-800 font-medium">{{ job.work_address }}</p>
              </div>
              <div v-if="job.func_type" class="bg-gray-50 rounded-lg p-3">
                <p class="text-xs text-gray-400">职能类型</p>
                <p class="text-gray-800 font-medium">{{ job.func_type }}</p>
              </div>
            </section>

            <section v-if="job.job_info">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">职位描述</h5>
              <div class="bg-gray-50 rounded-lg p-4 text-sm text-gray-700 whitespace-pre-line max-h-[400px] overflow-y-auto">{{ job.job_info }}</div>
            </section>

            <section v-if="job.job_welfare || (job.job_welf_detail && job.job_welf_detail.length > 0)">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">福利待遇</h5>
              <div class="flex flex-wrap gap-2">
                <span v-if="job.job_welfare" class="px-3 py-1 rounded-full bg-green-50 text-green-700 text-xs">{{ job.job_welfare }}</span>
                <span v-for="w in (job.job_welf_detail || [])" :key="w.code" class="px-3 py-1 rounded-full bg-green-50 text-green-700 text-xs">{{ w.value }}</span>
              </div>
            </section>

            <section v-if="job.pskill_detail && job.pskill_detail.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">技能要求</h5>
              <div class="flex flex-wrap gap-2">
                <span v-for="s in job.pskill_detail" :key="s.code" class="px-3 py-1 rounded-full bg-blue-50 text-blue-700 text-xs">{{ s.value }}</span>
              </div>
            </section>

            <section v-if="job.job_keywords" class="bg-gray-50 rounded-lg p-3">
              <p class="text-xs text-gray-400">关键词</p>
              <p class="text-gray-700 text-sm">{{ job.job_keywords }}</p>
            </section>

            <section class="grid grid-cols-3 gap-3 text-center border-t border-gray-100 pt-4">
              <div>
                <p class="text-xs text-gray-400">简历数</p>
                <p class="text-lg font-bold text-gray-800">{{ job.resume_count || 0 }}</p>
              </div>
              <div>
                <p class="text-xs text-gray-400">匹配数</p>
                <p class="text-lg font-bold text-primary-600">{{ job.matched_count || 0 }}</p>
              </div>
              <div>
                <p class="text-xs text-gray-400">已打招呼</p>
                <p class="text-lg font-bold text-green-600">{{ job.greeted_count || 0 }}</p>
              </div>
            </section>

            <div v-if="aiScoreMessage" :class="['p-3 rounded-lg text-sm', aiScoreSuccess ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700']">
              {{ aiScoreMessage }}
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { BackendJob } from '../api/jobs'

import { getJob, aiScoreJob } from '../api/jobs'

const props = defineProps<{
  visible: boolean
  jobId: number | null
}>()

defineEmits<{ close: [] }>()

const job = ref<BackendJob | null>(null)
const loading = ref(false)
const aiScoring = ref(false)
const aiScoreMessage = ref('')
const aiScoreSuccess = ref(false)

watch(() => props.visible, async (val) => {
  if (val && props.jobId) {
    loading.value = true
    try {
      job.value = await getJob(props.jobId)
    } catch (e) {
      console.error('Failed to load job detail:', e)
    } finally {
      loading.value = false
    }
  }
}, { immediate: true })

const gradeColor = computed(() => {
  if (!job.value) return 'bg-gray-400 text-white'
  return job.value.job_status === '24' ? 'bg-green-500 text-white' : 'bg-gray-400 text-white'
})

async function handleAiScore() {
  if (!job.value) return
  if (!confirm(`确认对该岗位下 ${job.value.resume_count || 0} 份简历进行AI评分？`)) return
  aiScoring.value = true
  aiScoreMessage.value = ''
  try {
    const res = await aiScoreJob(job.value.id)
    aiScoreSuccess.value = true
    aiScoreMessage.value = `AI评分完成，已评分 ${res.data?.scored_count ?? 0} 份简历`
  } catch (e: any) {
    aiScoreSuccess.value = false
    aiScoreMessage.value = e.message || 'AI评分失败'
  } finally {
    aiScoring.value = false
  }
}
</script>

