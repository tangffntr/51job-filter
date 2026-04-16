<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="visible"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
      >
        <div class="fixed inset-0 bg-black/50" @click="$emit('close')" />
        <div class="relative bg-white rounded-xl shadow-2xl w-full max-h-[90vh] overflow-hidden flex flex-col max-w-2xl">
          <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100 bg-gray-50/50">
            <div class="flex items-center gap-3">
              <h3 class="text-lg font-bold text-gray-800">简历详情</h3>
               <span v-if="resume" :class="['px-2 py-0.5 rounded-full text-xs font-bold', gradeColor]">
                 {{ displayGrade }} · {{ displayGradeLabel }}
               </span>
            </div>
            <button @click="$emit('close')" class="p-1 rounded-lg hover:bg-gray-200 transition-colors">
              <svg class="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div v-if="loading" class="flex-1 flex items-center justify-center py-20">
            <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>

          <div v-else-if="resume" class="flex-1 overflow-y-auto px-6 py-4 space-y-5">
            <section class="flex items-start gap-4">
              <div class="flex-1">
                <h4 class="text-xl font-bold text-gray-900">{{ resume.user_name || '-' }}</h4>
                <p class="text-sm text-gray-500 mt-0.5">{{ resume.sex === '男' ? '♂' : resume.sex === '女' ? '♀' : '' }} {{ resume.age }}岁 · {{ resume.work_year }}经验</p>
              </div>
              <div v-if="resume" class="text-center">
                <div :class="['w-16 h-16 rounded-full flex items-center justify-center text-white text-xl font-bold', gradeBgColor]">
                  {{ displayTotalScore }}
                </div>
                <p class="text-xs text-gray-400 mt-1">{{ scoreSource }}</p>
              </div>
            </section>

            <section class="grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
              <InfoRow label="应聘岗位" :value="resume.job_name" />
              <InfoRow label="学历" :value="resume.degree" />
              <InfoRow label="学校" :value="resume.school" />
              <InfoRow label="专业" :value="resume.major" />
              <InfoRow label="最近公司" :value="resume.recent_company" />
              <InfoRow label="最近职位" :value="resume.recent_position" />
              <InfoRow label="行业" :value="resume.recent_industry" />
              <InfoRow label="期望薪资" :value="resume.expect_salary" />
              <InfoRow label="所在地区" :value="resume.area" />
              <InfoRow label="期望地区" :value="resume.expect_area" />
              <InfoRow label="期望职能" :value="resume.expect_func" />
              <InfoRow label="来源" :value="resume.source" />
            </section>

            <section v-if="resume.skills && resume.skills.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">技能标签</h5>
              <div class="flex flex-wrap gap-1.5">
                <span
                  v-for="skill in resume.skills"
                  :key="skill"
                  class="px-2.5 py-1 bg-blue-50 text-blue-700 text-xs rounded-full"
                >{{ skill }}</span>
              </div>
            </section>

            <section v-if="resume.labels && resume.labels.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">标签</h5>
              <div class="flex flex-wrap gap-1.5">
                <span
                  v-for="label in resume.labels"
                  :key="label"
                  class="px-2.5 py-1 bg-gray-100 text-gray-600 text-xs rounded-full"
                >{{ label }}</span>
              </div>
            </section>

            <section v-if="scoreDimensions.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-3">评分维度</h5>
              <div class="space-y-3">
                <div v-for="dim in scoreDimensions" :key="dim.name" class="flex items-center gap-3">
                  <span class="w-20 text-xs text-gray-500 truncate" :title="dim.name">{{ dim.name }}</span>
                  <div class="flex-1 bg-gray-100 rounded-full h-4 overflow-hidden">
                    <div
                      class="h-full rounded-full bg-primary-500 transition-all duration-500"
                      :style="{ width: `${dim.maxScore > 0 ? (dim.score / dim.maxScore) * 100 : 0}%` }"
                    />
                  </div>
                  <span class="w-12 text-right text-xs text-gray-600 font-medium">{{ dim.score }}/{{ dim.maxScore }}</span>
                </div>
              </div>
            </section>

            <section v-if="analysisEntries.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">评分分析</h5>
              <div class="space-y-1.5">
                <div v-for="entry in analysisEntries" :key="entry[0]" class="flex gap-2 text-sm">
                  <span class="text-gray-500 whitespace-nowrap min-w-[80px]">{{ entry[0] }}:</span>
                  <span class="text-gray-700">{{ entry[1] }}</span>
                </div>
              </div>
            </section>

            <section v-if="mismatchReasons.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">不匹配原因</h5>
              <div class="space-y-1">
                <div v-for="(reason, idx) in mismatchReasons" :key="idx" class="flex items-start gap-2 text-sm">
                  <svg class="w-4 h-4 text-red-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <span class="text-red-600">{{ reason }}</span>
                </div>
              </div>
            </section>

            <section v-if="resume.self_evaluation">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">自我评价</h5>
              <p class="text-sm text-gray-600 bg-gray-50 rounded-lg p-3 whitespace-pre-wrap">{{ resume.self_evaluation }}</p>
            </section>

            <section v-if="resume.work_experience && resume.work_experience.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">工作经历</h5>
              <div class="space-y-3">
                <div v-for="(exp, idx) in resume.work_experience" :key="idx" class="border-l-2 border-primary-200 pl-3">
                  <div class="flex items-center gap-2">
                    <span class="text-sm font-medium text-gray-800">{{ exp.company }}</span>
                    <span class="text-xs text-gray-400">{{ exp.duration }}</span>
                  </div>
                  <p class="text-xs text-gray-500">{{ exp.position }}</p>
                  <p v-if="exp.description" class="text-xs text-gray-500 mt-1">{{ exp.description }}</p>
                </div>
              </div>
            </section>

            <section v-if="resume.education_experience && resume.education_experience.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">教育经历</h5>
              <div class="space-y-2">
                <div v-for="(edu, idx) in resume.education_experience" :key="idx" class="flex items-center gap-2 text-sm">
                  <span class="font-medium text-gray-700">{{ edu.school }}</span>
                  <span class="text-gray-400">·</span>
                  <span class="text-gray-500">{{ edu.major }}</span>
                  <span class="text-gray-400">·</span>
                  <span class="text-gray-500">{{ edu.degree }}</span>
                  <span class="text-xs text-gray-400">{{ edu.duration }}</span>
                </div>
              </div>
            </section>

            <section v-if="resume.project_experience && resume.project_experience.length > 0">
              <h5 class="text-sm font-semibold text-gray-700 mb-2">项目经历</h5>
              <div class="space-y-3">
                <div v-for="(proj, idx) in resume.project_experience" :key="idx" class="border-l-2 border-green-200 pl-3">
                  <div class="flex items-center gap-2">
                    <span class="text-sm font-medium text-gray-800">{{ proj.name }}</span>
                    <span v-if="proj.duration" class="text-xs text-gray-400">{{ proj.duration }}</span>
                  </div>
                  <p v-if="proj.role" class="text-xs text-gray-500">{{ proj.role }}</p>
                  <p v-if="proj.description" class="text-xs text-gray-500 mt-1">{{ proj.description }}</p>
                </div>
              </div>
            </section>

            <section v-if="resume?.ai_score?.enabled" class="border border-purple-200 rounded-lg overflow-hidden">
              <div class="bg-purple-50/50 px-4 py-2.5 border-b border-purple-200 flex items-center justify-between">
                <div class="flex items-center gap-3">
                  <h5 class="text-sm font-semibold text-purple-800">AI 评分分析</h5>
                  <span :class="['px-2.5 py-1 rounded-full text-xs font-bold', getGradeColor(resume.ai_score.grade)]">
                    {{ resume.ai_score.grade }} · {{ getGradeLabel(resume.ai_score.grade) }}
                  </span>
                  <span class="text-sm text-purple-700 font-medium">{{ resume.ai_score.total_score }}分</span>
                </div>
                <span v-if="resume.ai_score.metadata" class="text-xs text-purple-400">{{ resume.ai_score.metadata.model }} · {{ formatDate(resume.ai_score.metadata.timestamp) }}</span>
              </div>
              <div class="px-4 py-3 space-y-4">
                <div v-if="resume.ai_score.insights?.recommendation" class="text-sm text-gray-700 bg-purple-50/50 rounded-lg px-3 py-2">
                  {{ resume.ai_score.insights.recommendation }}
                </div>

                <div v-if="aiDimensionRows.length > 0">
                  <div class="grid grid-cols-[100px_60px_1fr] gap-2 text-xs text-gray-400 px-2 pb-2 border-b border-gray-100">
                    <span>维度</span><span class="text-center">打分</span><span>AI 分析</span>
                  </div>
                  <div class="space-y-0">
                    <div v-for="row in aiDimensionRows" :key="row.key" class="grid grid-cols-[100px_60px_1fr] gap-2 text-sm px-2 py-2 border-b border-gray-50 last:border-0">
                      <span class="text-gray-700 font-medium">{{ row.name }}</span>
                      <span class="text-center font-bold text-purple-700">{{ row.aiScore }}</span>
                      <span class="text-gray-600 text-xs leading-relaxed">{{ row.analysis }}</span>
                    </div>
                  </div>
                </div>

                <div v-if="resume.ai_score.insights">
                  <div class="flex gap-6">
                    <div v-if="resume.ai_score.insights.strengths?.length" class="flex-1">
                      <h6 class="text-xs font-semibold text-green-600 mb-1.5">优势</h6>
                      <div class="flex flex-wrap gap-1.5">
                        <span v-for="(s, i) in resume.ai_score.insights.strengths" :key="i" class="px-2.5 py-1 bg-green-50 text-green-700 text-xs rounded-full">{{ s }}</span>
                      </div>
                    </div>
                    <div v-if="resume.ai_score.insights.weaknesses?.length" class="flex-1">
                      <h6 class="text-xs font-semibold text-red-600 mb-1.5">不足</h6>
                      <div class="flex flex-wrap gap-1.5">
                        <span v-for="(w, i) in resume.ai_score.insights.weaknesses" :key="i" class="px-2.5 py-1 bg-red-50 text-red-700 text-xs rounded-full">{{ w }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </section>
          </div>

          <div v-if="resume" class="px-6 py-3 border-t border-gray-100 bg-gray-50/50 flex items-center justify-between">
            <div class="flex items-center gap-4 text-xs text-gray-400">
              <span v-if="resume.greeted">✓ 已打招呼</span>
              <span v-if="resume.greeting_time">打招呼时间: {{ formatDate(resume.greeting_time) }}</span>
              <span v-if="resume.created_at">创建: {{ formatDate(resume.created_at) }}</span>
            </div>
            <div class="flex items-center gap-2">
              <button
                @click="$emit('close')"
                class="px-4 py-1.5 text-sm border border-gray-300 rounded-lg text-gray-600 hover:bg-gray-50 transition-colors"
              >
                关闭
              </button>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, watch, ref, reactive, onMounted } from 'vue'
import type { Resume, ResumeScore, Grade } from '../types'
import { getGradeFromScore, getGradeColor, getGradeBarColor, getGradeLabel } from '../types'
import { getResume } from '../api/resumes'
import { getSetting } from '../api/settings'
import InfoRow from './InfoRow.vue'

const props = defineProps<{
  visible: boolean
  resume: Resume | null
}>()

defineEmits<{
  close: []
}>()

const loading = ref(false)
const fullResume = ref<Resume | null>(null)

watch(() => props.visible, async (val) => {
  if (val && props.resume) {
    loading.value = true
    fullResume.value = props.resume
    try {
      const data = await getResume(String(props.resume.id))
      fullResume.value = data
    } catch {
      fullResume.value = props.resume
    } finally {
      loading.value = false
    }
  } else {
    fullResume.value = null
  }
})

const resume = computed(() => fullResume.value || props.resume)

const hasAi = computed(() => !!(resume.value?.ai_score?.enabled))
const aiGrade = computed(() => resume.value?.ai_score?.grade || '')
const aiScore = computed(() => resume.value?.ai_score?.total_score || 0)

const displayGrade = computed(() => hasAi.value ? aiGrade.value : getGradeFromScore(resume.value?.score ?? null))
const displayGradeLabel = computed(() => getGradeLabel(displayGrade.value))
const displayTotalScore = computed(() => hasAi.value ? aiScore.value : totalScore.value)
const scoreSource = computed(() => hasAi.value ? 'AI评分' : '系统评分')

const grade = computed(() => displayGrade.value)
const gradeColor = computed(() => getGradeColor(grade.value))
const gradeBgColor = computed(() => getGradeBarColor(grade.value))
const gradeLabel = computed(() => displayGradeLabel.value)

const AI_DIMENSION_NAMES: Record<string, string> = {
  job_title: '岗位匹配',
  work_experience: '工作经验',
  hard_skills: '硬技能',
  degree: '学历匹配',
  salary: '薪资匹配',
  location: '地区匹配',
  age: '年龄匹配',
}

const SCORE_DIMENSION_NAMES: Record<string, string> = {
  job_title_score: '岗位匹配',
  work_exp_score: '工作经验',
  skills_score: '技能匹配',
  degree_score: '学历匹配',
  salary_score: '薪资匹配',
  location_score: '地区匹配',
  age_score: '年龄匹配',
}

const SCORE_DIMENSION_MAX = reactive<Record<string, number>>({
  job_title_score: 28,
  work_exp_score: 28,
  skills_score: 20,
  degree_score: 10,
  salary_score: 6,
  location_score: 5,
  age_score: 3,
})

const DIMENSION_ID_MAP: Record<string, string> = {
  job_title: 'job_title_score',
  work_experience: 'work_exp_score',
  hard_skills: 'skills_score',
  degree: 'degree_score',
  salary: 'salary_score',
  location: 'location_score',
  age: 'age_score',
}

async function loadDimensionMax() {
  try {
    const rules = await getSetting('scoring_rules')
    if (rules && typeof rules === 'object') {
      const dims = (rules as any).dimensions || []
      for (const dim of dims) {
        const scoreKey = DIMENSION_ID_MAP[dim.id]
        if (scoreKey && typeof dim.max_score === 'number') {
          SCORE_DIMENSION_MAX[scoreKey] = dim.max_score
        }
      }
    }
  } catch { /* use defaults */ }
}

onMounted(loadDimensionMax)

function normalizeScore(score: ResumeScore | number | null) {
  if (!score || typeof score === 'number') return null
  if (score.scores) return score
  const flat = score as unknown as Record<string, unknown>
  return {
    scores: {
      job_title_score: (flat.job_title_score as number) || 0,
      work_exp_score: (flat.work_exp_score as number) || 0,
      skills_score: (flat.skills_score as number) || 0,
      degree_score: (flat.degree_score as number) || 0,
      salary_score: (flat.salary_score as number) || 0,
      location_score: (flat.location_score as number) || 0,
      age_score: (flat.age_score as number) || 0,
    },
    analysis: {
      job_title_score: (flat.job_title_analysis as string) || '',
      work_exp_score: (flat.work_exp_analysis as string) || '',
      skills_score: (flat.skills_analysis as string) || '',
      degree_score: (flat.degree_analysis as string) || '',
      salary_score: (flat.salary_analysis as string) || '',
      location_score: (flat.location_analysis as string) || '',
      age_score: (flat.age_analysis as string) || '',
    },
    total: (flat.total_score as number) || 0,
    grade: (flat.grade as string) || '',
    gradeDesc: (flat.grade_desc as string) || '',
    mismatch_reasons: (flat.mismatch_reasons as string[]) || [],
  }
}

const normalizedScore = computed(() => normalizeScore(resume.value?.score ?? null))

const totalScore = computed(() => {
  const s = resume.value?.score
  if (!s) return 0
  if (typeof s === 'object') {
    const obj = s as unknown as Record<string, unknown>
    if ('total' in obj) return obj.total as number
    if ('total_score' in obj) return obj.total_score as number
  }
  return s as unknown as number
})

const scoreDimensions = computed(() => {
  const ns = normalizedScore.value
  if (!ns || !ns.scores) return []
  return Object.entries(ns.scores).map(([key, val]) => ({
    name: SCORE_DIMENSION_NAMES[key] || key,
    score: val as number,
    maxScore: SCORE_DIMENSION_MAX[key] ?? 25,
    weight: 1,
    analysis: (ns.analysis?.[key] as string) || '',
  }))
})

const analysisEntries = computed(() => {
  const ns = normalizedScore.value
  if (!ns || !ns.analysis) return []
  return Object.entries(ns.analysis)
    .filter(([, v]) => v)
    .map(([key, val]) => [SCORE_DIMENSION_NAMES[key] || key, val])
})

const mismatchReasons = computed(() => {
  const ns = normalizedScore.value
  if (!ns) return []
  return ns.mismatch_reasons || []
})

const aiDimensionRows = computed(() => {
  const ai = resume.value?.ai_score
  if (!ai?.enabled || !ai.dimensions) return []
  return Object.entries(ai.dimensions).map(([key, dim]) => ({
    key,
    name: AI_DIMENSION_NAMES[key] || SCORE_DIMENSION_NAMES[key + '_score'] || key,
    aiScore: dim.score,
    analysis: dim.analysis || '',
  }))
})

function formatDate(dateStr: string | null) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}
</script>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
</style>
