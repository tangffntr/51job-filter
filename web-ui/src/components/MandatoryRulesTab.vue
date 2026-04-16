<template>
  <div class="flex gap-6" style="min-height: 500px">
    <div class="w-64 flex-shrink-0">
      <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
        <h3 class="text-sm font-semibold text-gray-800 mb-3">岗位列表</h3>
        <input
          v-model="jobSearch"
          type="text"
          placeholder="搜索岗位..."
          class="w-full px-3 py-1.5 border border-gray-300 rounded-lg text-sm mb-3 focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
        />
        <div class="space-y-1 max-h-[460px] overflow-y-auto">
          <button
            v-for="job in filteredJobs"
            :key="job.job_id"
            @click="selectJob(job)"
            :class="[
              'w-full text-left px-3 py-2 rounded-lg text-sm transition-colors',
              selectedJobId === job.job_id
                ? 'bg-primary-50 text-primary-700 font-medium'
                : 'text-gray-700 hover:bg-gray-50',
            ]"
          >
            <div class="truncate">{{ job.job_name }}</div>
            <div class="text-xs text-gray-400 truncate">{{ job.co_name }}</div>
          </button>
          <div v-if="filteredJobs.length === 0" class="text-xs text-gray-400 text-center py-4">
            暂无岗位
          </div>
        </div>
      </div>
    </div>

    <div class="flex-1">
      <div v-if="!selectedJobId" class="flex items-center justify-center h-full text-gray-400 text-sm">
        请从左侧选择一个岗位
      </div>

      <div v-else class="space-y-6">
        <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <div class="flex items-center justify-between mb-4">
            <div>
              <h3 class="text-base font-semibold text-gray-800">{{ currentRule.job_name }}</h3>
              <p class="text-xs text-gray-400 mt-0.5">岗位ID: {{ currentRule.job_id }}</p>
            </div>
            <label class="flex items-center gap-2 cursor-pointer">
              <span class="text-sm text-gray-600">{{ currentRule.enabled ? '已启用' : '已关闭' }}</span>
              <input
                type="checkbox"
                v-model="currentRule.enabled"
                class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
              />
            </label>
          </div>

          <div class="space-y-5">
            <div>
              <h4 class="text-sm font-medium text-gray-700 mb-3">客观筛选条件</h4>
              <div class="space-y-3">
                <div class="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                  <input
                    type="checkbox"
                    v-model="currentRule.objective_filters.degree.enabled"
                    class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                  />
                  <span class="text-sm text-gray-700 w-16">学历要求</span>
                  <select
                    v-model="currentRule.objective_filters.degree.min_degree"
                    :disabled="!currentRule.objective_filters.degree.enabled"
                    class="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100 disabled:text-gray-400"
                  >
                    <option value="">不限</option>
                    <option value="初中">初中</option>
                    <option value="高中">高中</option>
                    <option value="中技/中专">中技/中专</option>
                    <option value="大专">大专</option>
                    <option value="本科">本科</option>
                    <option value="硕士">硕士</option>
                    <option value="博士">博士</option>
                  </select>
                </div>

                <div class="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                  <input
                    type="checkbox"
                    v-model="currentRule.objective_filters.age.enabled"
                    class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                  />
                  <span class="text-sm text-gray-700 w-16">年龄范围</span>
                  <div class="flex items-center gap-2 flex-1">
                    <input
                      v-model.number="currentRule.objective_filters.age.min_age"
                      type="number"
                      min="16"
                      max="65"
                      :disabled="!currentRule.objective_filters.age.enabled"
                      class="w-20 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100 disabled:text-gray-400"
                    />
                    <span class="text-gray-400">-</span>
                    <input
                      v-model.number="currentRule.objective_filters.age.max_age"
                      type="number"
                      min="16"
                      max="65"
                      :disabled="!currentRule.objective_filters.age.enabled"
                      class="w-20 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100 disabled:text-gray-400"
                    />
                  </div>
                </div>

                <div class="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                  <input
                    type="checkbox"
                    v-model="currentRule.objective_filters.work_year.enabled"
                    class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                  />
                  <span class="text-sm text-gray-700 w-16">工作年限</span>
                  <div class="flex items-center gap-1 flex-1">
                    <span class="text-sm text-gray-500">至少</span>
                    <input
                      v-model.number="currentRule.objective_filters.work_year.min_work_years"
                      type="number"
                      min="0"
                      max="30"
                      :disabled="!currentRule.objective_filters.work_year.enabled"
                      class="w-20 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100 disabled:text-gray-400"
                    />
                    <span class="text-sm text-gray-500">年</span>
                  </div>
                </div>

                <div class="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                  <input
                    type="checkbox"
                    v-model="currentRule.objective_filters.gender.enabled"
                    class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                  />
                  <span class="text-sm text-gray-700 w-16">性别要求</span>
                  <select
                    v-model="currentRule.objective_filters.gender.required_gender"
                    :disabled="!currentRule.objective_filters.gender.enabled"
                    class="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100 disabled:text-gray-400"
                  >
                    <option value="不限">不限</option>
                    <option value="男">男</option>
                    <option value="女">女</option>
                  </select>
                </div>
              </div>
            </div>

            <div class="border-t border-gray-100 pt-5">
              <h4 class="text-sm font-medium text-gray-700 mb-3">AI 智能识别</h4>
              <div class="space-y-4">
                <div class="p-3 bg-gray-50 rounded-lg">
                  <div class="flex items-center gap-3 mb-2">
                    <input
                      type="checkbox"
                      v-model="currentRule.ai_required_checks.certificates.enabled"
                      class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                    />
                    <span class="text-sm text-gray-700 font-medium">必需证书</span>
                  </div>
                  <div class="flex flex-wrap gap-2 mb-2">
                    <span
                      v-for="(cert, idx) in currentRule.ai_required_checks.certificates.items"
                      :key="idx"
                      class="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-gray-200 rounded-full text-xs text-gray-700"
                    >
                      {{ cert }}
                      <button
                        @click="removeItem(currentRule.ai_required_checks.certificates.items, idx)"
                        class="text-gray-400 hover:text-red-500"
                      >×</button>
                    </span>
                  </div>
                  <div class="flex gap-2">
                    <input
                      v-model="newCertificate"
                      type="text"
                      placeholder="输入证书名称"
                      :disabled="!currentRule.ai_required_checks.certificates.enabled"
                      class="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100"
                      @keydown.enter="addItem(currentRule.ai_required_checks.certificates.items, newCertificate); newCertificate = ''"
                    />
                    <button
                      @click="addItem(currentRule.ai_required_checks.certificates.items, newCertificate); newCertificate = ''"
                      :disabled="!currentRule.ai_required_checks.certificates.enabled"
                      class="px-3 py-1.5 text-xs bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed"
                    >添加</button>
                  </div>
                </div>

                <div class="p-3 bg-gray-50 rounded-lg">
                  <div class="flex items-center gap-3 mb-2">
                    <input
                      type="checkbox"
                      v-model="currentRule.ai_required_checks.skills.enabled"
                      class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                    />
                    <span class="text-sm text-gray-700 font-medium">必需技能</span>
                  </div>
                  <div class="flex flex-wrap gap-2 mb-2">
                    <span
                      v-for="(skill, idx) in currentRule.ai_required_checks.skills.items"
                      :key="idx"
                      class="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-gray-200 rounded-full text-xs text-gray-700"
                    >
                      {{ skill }}
                      <button
                        @click="removeItem(currentRule.ai_required_checks.skills.items, idx)"
                        class="text-gray-400 hover:text-red-500"
                      >×</button>
                    </span>
                  </div>
                  <div class="flex gap-2">
                    <input
                      v-model="newSkill"
                      type="text"
                      placeholder="输入技能名称"
                      :disabled="!currentRule.ai_required_checks.skills.enabled"
                      class="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none disabled:bg-gray-100"
                      @keydown.enter="addItem(currentRule.ai_required_checks.skills.items, newSkill); newSkill = ''"
                    />
                    <button
                      @click="addItem(currentRule.ai_required_checks.skills.items, newSkill); newSkill = ''"
                      :disabled="!currentRule.ai_required_checks.skills.enabled"
                      class="px-3 py-1.5 text-xs bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed"
                    >添加</button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="flex justify-end gap-3">
          <button
            @click="autoExtract"
            :disabled="extracting"
            class="px-4 py-2 border border-purple-400 text-purple-600 text-sm rounded-lg hover:bg-purple-50 transition-colors disabled:opacity-50"
          >
            {{ extracting ? '识别中...' : '自动识别' }}
          </button>
          <button
            @click="resetCurrentRule"
            class="px-4 py-2 border border-gray-300 text-sm rounded-lg text-gray-600 hover:bg-gray-50 transition-colors"
          >
            重置规则
          </button>
          <button
            @click="saveRule"
            :disabled="saving"
            class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            {{ saving ? '保存中...' : '保存规则' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { getSetting, updateSetting } from '../api/settings'
import { getJobs } from '../api/jobs'
import { http } from '../lib/http'
import { useToast } from '../composables/toast'
import type { MandatoryRule, MandatoryObjectiveFilters, MandatoryAIChecks } from '../types'

interface JobItem {
  job_id: string
  job_name: string
  co_name: string
}

function makeDefaultFilters(): MandatoryObjectiveFilters {
  return {
    degree: { enabled: false, min_degree: '', degree_code: '' },
    age: { enabled: false, min_age: 18, max_age: 65 },
    work_year: { enabled: false, min_work_years: 0 },
    gender: { enabled: false, required_gender: '不限' },
  }
}

function makeDefaultChecks(): MandatoryAIChecks {
  return {
    certificates: { enabled: false, items: [] },
    skills: { enabled: false, items: [] },
  }
}

function makeDefaultRule(jobId: string, jobName: string): MandatoryRule {
  return {
    job_id: jobId,
    job_name: jobName,
    enabled: false,
    objective_filters: makeDefaultFilters(),
    ai_required_checks: makeDefaultChecks(),
  }
}

const jobs = ref<JobItem[]>([])
const jobSearch = ref('')
const selectedJobId = ref('')
const saving = ref(false)
const extracting = ref(false)
const newCertificate = ref('')
const newSkill = ref('')
const rulesMap = reactive<Record<string, MandatoryRule>>({})
const toast = useToast()

const filteredJobs = computed(() => {
  const q = jobSearch.value.toLowerCase()
  if (!q) return jobs.value
  return jobs.value.filter(j =>
    j.job_name.toLowerCase().includes(q) || j.co_name.toLowerCase().includes(q)
  )
})

const currentRule = computed(() => {
  if (!selectedJobId.value) return makeDefaultRule('', '')
  return rulesMap[selectedJobId.value] || makeDefaultRule(selectedJobId.value, '')
})

function addItem(arr: string[], val: string) {
  const trimmed = val.trim()
  if (trimmed && !arr.includes(trimmed)) arr.push(trimmed)
}

function removeItem(arr: string[], idx: number) {
  arr.splice(idx, 1)
}

function selectJob(job: JobItem) {
  selectedJobId.value = job.job_id
  if (!rulesMap[job.job_id]) {
    rulesMap[job.job_id] = makeDefaultRule(job.job_id, job.job_name)
  }
}

function resetCurrentRule() {
  if (!selectedJobId.value) return
  const job = jobs.value.find(j => j.job_id === selectedJobId.value)
  rulesMap[selectedJobId.value] = makeDefaultRule(
    selectedJobId.value,
    job?.job_name || ''
  )
}

async function loadJobs() {
  try {
    const res = await getJobs()
    const d = res as unknown as { code: number; data: JobItem[] }
    const list = d.data || d
    jobs.value = (Array.isArray(list) ? list : []).map((j: any) => ({
      job_id: j.job_id,
      job_name: j.job_name,
      co_name: j.co_name,
    }))
  } catch {
    jobs.value = []
  }
}

async function loadRules() {
  try {
    const data = await getSetting('mandatory_rules')
    if (data && typeof data === 'object') {
      const map = data as Record<string, any>
      for (const [k, v] of Object.entries(map)) {
        if (v && typeof v === 'object') {
          const rule = v as MandatoryRule
          rulesMap[k] = {
            ...makeDefaultRule(rule.job_id || k, rule.job_name || ''),
            ...rule,
            objective_filters: { ...makeDefaultFilters(), ...rule.objective_filters },
            ai_required_checks: {
              ...makeDefaultChecks(),
              ...rule.ai_required_checks,
              certificates: { ...makeDefaultChecks().certificates, ...(rule.ai_required_checks?.certificates || {}) },
              skills: { ...makeDefaultChecks().skills, ...(rule.ai_required_checks?.skills || {}) },
            },
          }
        }
      }
    }
  } catch {
    // no saved rules yet
  }
}

async function autoExtract() {
  if (!selectedJobId.value) return
  extracting.value = true
  try {
    const res = await http.post<{ code: number; message: string; data: MandatoryRule }>(
      '/api/settings/auto-extract-mandatory',
      { job_id: selectedJobId.value }
    )
    const d = res as any
    const rule = d.data || d
    if (rule) {
      rulesMap[selectedJobId.value] = {
        ...makeDefaultRule(selectedJobId.value, rule.job_name || currentRule.value.job_name),
        ...rule,
        objective_filters: { ...makeDefaultFilters(), ...(rule.objective_filters || {}) },
        ai_required_checks: {
          certificates: { ...makeDefaultChecks().certificates, ...(rule.ai_required_checks?.certificates || {}) },
          skills: { ...makeDefaultChecks().skills, ...(rule.ai_required_checks?.skills || {}) },
        },
      }
      const certs = rule.ai_required_checks?.certificates?.items || []
      const skills = rule.ai_required_checks?.skills?.items || []
      const parts: string[] = []
      if (rule.objective_filters?.degree?.enabled) parts.push(`学历: ${rule.objective_filters.degree.min_degree}`)
      if (rule.objective_filters?.age?.enabled) parts.push(`年龄: ${rule.objective_filters.age.min_age}-${rule.objective_filters.age.max_age}`)
      if (rule.objective_filters?.work_year?.enabled) parts.push(`年限: ${rule.objective_filters.work_year.min_work_years}年`)
      if (certs.length) parts.push(`证书: ${certs.join('、')}`)
      if (skills.length) parts.push(`技能: ${skills.join('、')}`)
      toast.show(parts.length ? `识别成功: ${parts.join('；')}` : '识别完成，未发现明确强制要求', 'success')
    }
  } catch (e: any) {
    toast.show(e.message || '自动识别失败', 'error')
  } finally {
    extracting.value = false
  }
}

async function saveRule() {
  if (!selectedJobId.value) return
  saving.value = true
  try {
    const current = rulesMap[selectedJobId.value]
    const payload = { ...rulesMap }
    await updateSetting('mandatory_rules', payload)
    toast.show('强制规则已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadJobs(), loadRules()])
})
</script>
