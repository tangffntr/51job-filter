<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">评分配置</h2>
      <router-link
        to="/settings"
        class="px-4 py-2 border border-gray-300 text-sm rounded-lg text-gray-600 hover:bg-gray-50 transition-colors"
      >
        返回设置
      </router-link>
    </div>

    <div v-if="loading" class="flex justify-center py-20">
      <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
    </div>

    <template v-else>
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

      <div v-if="activeTab === 'system'">
        <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 class="text-base font-semibold text-gray-800 mb-4">等级阈值</h3>
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b border-gray-200">
                  <th class="text-left py-2 px-3 text-gray-500 font-medium">等级</th>
                  <th class="text-left py-2 px-3 text-gray-500 font-medium">最低分</th>
                  <th class="text-left py-2 px-3 text-gray-500 font-medium">最高分</th>
                  <th class="text-left py-2 px-3 text-gray-500 font-medium">描述</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="gradeKey in gradeKeys"
                  :key="gradeKey"
                  class="border-b border-gray-100"
                >
                  <td class="py-2 px-3">
                    <span
                      class="inline-block px-2 py-0.5 rounded text-xs font-bold"
                      :style="{ backgroundColor: grades[gradeKey].color, color: gradeKey === 'B' ? '#111' : '#fff' }"
                    >
                      {{ gradeKey }}
                    </span>
                  </td>
                  <td class="py-2 px-3">
                    <input
                      v-model.number="grades[gradeKey].min"
                      type="number"
                      class="w-20 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
                    />
                  </td>
                  <td class="py-2 px-3 text-gray-500">{{ grades[gradeKey].max }}</td>
                  <td class="py-2 px-3">
                    <input
                      v-model="grades[gradeKey].description"
                      type="text"
                      class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mt-6">
          <h3 class="text-base font-semibold text-gray-800 mb-4">评分维度</h3>
          <div class="flex items-center justify-between mb-3">
            <p class="text-xs text-gray-400">调整各维度最高分，权重自动按比例计算。总分需等于100分。</p>
            <div class="flex items-center gap-2">
              <span class="text-xs text-gray-500">总分:</span>
              <span :class="['text-sm font-bold', totalMaxScore === 100 ? 'text-green-600' : 'text-red-500']">{{ totalMaxScore }}</span>
              <span v-if="totalMaxScore !== 100" class="text-xs text-red-500">（需调整为100）</span>
            </div>
          </div>
          <div class="space-y-4">
            <div
              v-for="(dim, idx) in dimensions"
              :key="dim.id"
              class="border border-gray-200 rounded-lg"
            >
              <div class="flex items-center gap-4 p-4">
                <input
                  type="checkbox"
                  v-model="dim.enabled"
                  class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
                />
                <span class="text-sm font-medium text-gray-800 w-20">{{ dim.name }}</span>
                <div class="flex items-center gap-2">
                  <label class="text-xs text-gray-500">最高分</label>
                  <input
                    v-model.number="dim.max_score"
                    type="number"
                    min="0"
                    class="w-20 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
                  />
                </div>
                <span class="text-xs text-gray-400">{{ (dim.weight * 100).toFixed(0) }}%</span>
                <button
                  @click="toggleExpand(idx)"
                  class="ml-auto text-xs text-gray-400 hover:text-gray-600 transition-colors"
                >
                  {{ expanded[idx] ? '收起参数' : '展开参数' }}
                </button>
              </div>
              <div v-if="expanded[idx]" class="border-t border-gray-100 bg-gray-50 p-4">
                <div class="grid grid-cols-2 gap-3">
                  <div v-for="(val, key) in dim.params" :key="key" class="flex items-center gap-2">
                    <label class="text-xs text-gray-500 w-32 truncate" :title="String(key)">{{ String(key) }}</label>
                    <input
                      :value="formatParam(val)"
                      @input="onParamChange(dim, String(key), ($event.target as HTMLInputElement).value)"
                      type="text"
                      class="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-mono focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="flex justify-end gap-3 mt-6">
          <button
            @click="resetSystem"
            class="px-4 py-2 border border-gray-300 text-sm rounded-lg text-gray-600 hover:bg-gray-50 transition-colors"
          >
            恢复默认
          </button>
          <button
            @click="saveSystem"
            :disabled="saving"
            class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            {{ saving ? '保存中...' : '保存配置' }}
          </button>
        </div>
      </div>

      <div v-if="activeTab === 'ai'" class="flex flex-col" style="height: calc(100vh - 10rem)">
        <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6 flex flex-col flex-1 min-h-0">
          <div class="flex items-center justify-between mb-3 flex-shrink-0">
            <div>
              <h3 class="text-base font-semibold text-gray-800">AI 评分提示词</h3>
              <p class="text-xs text-gray-400 mt-0.5">
                左侧编辑各维度提示词模板，右侧预览实际发送给AI的完整提示词。AI 连接配置请在
                <router-link to="/settings" class="text-primary-600 hover:underline">系统设置</router-link>
                中配置。
              </p>
            </div>
            <div class="flex gap-2">
              <button
                @click="resetPrompts"
                class="px-3 py-1.5 border border-gray-300 text-xs rounded-lg text-gray-600 hover:bg-gray-50 transition-colors"
              >
                加载默认提示词
              </button>
              <button
                @click="saveAI"
                :disabled="saving"
                class="px-3 py-1.5 bg-primary-600 text-white text-xs rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
              >
                {{ saving ? '保存中...' : '保存提示词' }}
              </button>
            </div>
          </div>
          <div class="flex gap-4 flex-1 min-h-0">
            <div class="w-1/3 flex flex-col min-h-0 border border-gray-200 rounded-lg overflow-hidden">
              <div class="flex gap-0 border-b border-gray-200 flex-shrink-0">
                <button
                  v-for="pt in promptTabs"
                  :key="pt.key"
                  @click="activePrompt = pt.key"
                  :class="[
                    'flex-1 px-3 py-2 text-xs font-medium transition-colors border-b-2 -mb-px',
                    activePrompt === pt.key
                      ? 'border-primary-600 text-primary-600 bg-primary-50/50'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-50',
                  ]"
                >
                  {{ pt.label }}
                </button>
              </div>
              <div class="flex-1 min-h-0">
                <textarea
                  v-model="aiConfig.prompts[activePrompt]"
                  class="w-full h-full px-3 py-2 text-xs font-mono focus:ring-0 focus:outline-none resize-none border-0"
                  :placeholder="`编辑${promptTabs.find(p => p.key === activePrompt)?.label}提示词模板...`"
                ></textarea>
              </div>
            </div>
            <div class="flex-1 flex flex-col min-h-0 border border-gray-200 rounded-lg overflow-hidden">
              <div class="px-4 py-2 bg-gray-50 border-b border-gray-200 flex-shrink-0 flex items-center justify-between">
                <span class="text-xs font-medium text-gray-600">完整提示词预览</span>
                <span class="text-xs text-gray-400">包含岗位信息、强制规则、候选人、评分标准、返回格式</span>
              </div>
              <div class="flex-1 min-h-0 overflow-y-auto p-4">
                <pre class="text-xs font-mono whitespace-pre-wrap text-gray-700 leading-relaxed">{{ fullPreview }}</pre>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-if="activeTab === 'mandatory'">
        <MandatoryRulesTab />
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { getSetting, updateSetting } from '../api/settings'
import MandatoryRulesTab from '../components/MandatoryRulesTab.vue'
import { useToast } from '../composables/toast'
import type { ScoringDimension, GradeThreshold, AIConfig, MandatoryRule } from '../types'

const DEFAULT_RULES = {
  version: '2.0',
  dimensions: [
    { id: 'job_title', name: '岗位匹配', weight: 0.28, max_score: 28, enabled: true, params: { expect_work_func: 28, recent_func_type: 24, work_func: 18, missing: 14 } },
    { id: 'work_experience', name: '工作经验', weight: 0.28, max_score: 28, enabled: true, params: { time_weights: [1.0, 0.8, 0.6, 0.4, 0.2], position_max: 12, industry_max: 8, max_works: 5 } },
    { id: 'hard_skills', name: '硬技能', weight: 0.20, max_score: 20, enabled: true, params: { jaccard_weight: 20, bonus_scores: {} } },
    { id: 'degree', name: '学历', weight: 0.10, max_score: 10, enabled: true, params: { degree_levels: {} } },
    { id: 'salary', name: '期望薪资', weight: 0.06, max_score: 6, enabled: true, params: { perfect_ratio: 1.0, acceptable_ratio: 0.85, default: 4 } },
    { id: 'location', name: '地域匹配', weight: 0.05, max_score: 5, enabled: true, params: { exact: 5, current_location: 4, same_province: 2, missing: 5 } },
    { id: 'age', name: '年龄', weight: 0.03, max_score: 3, enabled: true, params: { perfect_range: 3, slightly_over: 2, acceptable_range: 10 } },
  ],
  grades: {
    S: { min: 85, max: 100, description: '优秀匹配，强烈推荐', color: '#00C853' },
    A: { min: 70, max: 84.9, description: '良好匹配，推荐面试', color: '#64DD17' },
    B: { min: 55, max: 69.9, description: '基本匹配，可考虑', color: '#FFD600' },
    C: { min: 40, max: 54.9, description: '匹配度一般，需要权衡', color: '#FF9100' },
    D: { min: 0, max: 39.9, description: '不匹配，不推荐', color: '#EF4444' },
  },
  ai_config: {
    enabled: false,
    provider: 'deepseek',
    api_base: 'https://api.siliconflow.cn/v1',
    model: 'deepseek-ai/DeepSeek-V3.2',
    api_key: '',
    temperature: 0.3,
    max_tokens: 1000,
    batch_size: 5,
    timeout: 240,
    max_retries: 3,
    cache_enabled: false,
    mock_mode: false,
    prompts: { job_title: '', work_experience: '', hard_skills: '' },
  },
}

const loading = ref(true)
const saving = ref(false)
const activeTab = ref('system')
const activePrompt = ref<keyof AIConfig['prompts']>('job_title')
const expanded = ref<Record<number, boolean>>({})
const mandatoryRules = ref<Record<string, MandatoryRule>>({})

const tabs = [
  { key: 'system', label: '系统评分' },
  { key: 'ai', label: 'AI评分' },
  { key: 'mandatory', label: '强制规则' },
]

const promptTabs = [
  { key: 'job_title' as const, label: '岗位匹配' },
  { key: 'work_experience' as const, label: '工作经验' },
  { key: 'hard_skills' as const, label: '硬技能' },
]

const gradeKeys = ['S', 'A', 'B', 'C', 'D'] as const

const dimensions = reactive<ScoringDimension[]>([])
const grades = reactive<Record<string, GradeThreshold>>({})
const aiConfig = reactive<AIConfig>({
  enabled: false,
  provider: '',
  api_base: '',
  model: '',
  api_key: '',
  temperature: 0.3,
  max_tokens: 1000,
  batch_size: 5,
  timeout: 240,
  max_retries: 3,
  cache_enabled: false,
  mock_mode: false,
  prompts: { job_title: '', work_experience: '', hard_skills: '' },
})

const toast = useToast()

function toggleExpand(idx: number) {
  expanded.value[idx] = !expanded.value[idx]
}

function formatParam(val: unknown): string {
  if (typeof val === 'object' && val !== null) return JSON.stringify(val)
  return String(val ?? '')
}

function onParamChange(dim: ScoringDimension, key: string, raw: string) {
  try {
    dim.params[key] = JSON.parse(raw)
  } catch {
    dim.params[key] = raw
  }
}

function applyRules(data: any) {
  const rules = data || DEFAULT_RULES

  dimensions.length = 0
  const srcDims = rules.dimensions || DEFAULT_RULES.dimensions
  for (const d of srcDims) {
    dimensions.push({ ...d, params: { ...d.params } })
  }

  const srcGrades = rules.grades || DEFAULT_RULES.grades
  for (const k of Object.keys(srcGrades)) {
    grades[k] = { ...srcGrades[k] }
  }

  const srcAI = rules.ai_config || DEFAULT_RULES.ai_config
  const savedPrompts = srcAI.prompts || {}
  const finalPrompts: Record<string, string> = {}
  for (const k of ['job_title', 'work_experience', 'hard_skills']) {
    finalPrompts[k] = (savedPrompts as Record<string, string>)[k] || DEFAULT_PROMPTS[k] || ''
  }
  Object.assign(aiConfig, {
    ...srcAI,
    prompts: finalPrompts,
  })
  syncWeights()
}

async function loadConfig() {
  loading.value = true
  try {
    const scoringRules = await getSetting('scoring_rules')
    applyRules(scoringRules)
  } catch {
    applyRules(DEFAULT_RULES)
  } finally {
    loading.value = false
  }
  try {
    const rules = await getSetting('mandatory_rules')
    if (rules && typeof rules === 'object') mandatoryRules.value = rules as Record<string, MandatoryRule>
  } catch { /* ignore */ }
}

const fullPreview = computed(() => buildFullPreview())

const DEFAULT_PROMPTS: Record<string, string> = {
  job_title: `你是一位专业的招聘专家。请深度评估候选人简历与岗位的匹配度。

## 岗位信息
- 职位名称: {job_name}
- 职能编码: {job_code}
- 职位描述: {job_desc}
- 关键要求: {job_requirements}

## 候选人简历
- 期望职位: {expect_position}
- 最近职位: {recent_position}
- 工作经历: {work_history}
- 技能标签: {skills}

## 评估要求
请从以下维度评分（满分{max_score}分）：
1. 职位匹配度：候选人类别是否与岗位匹配，考虑职业发展路径的连贯性
2. 经验相关性：工作经历与岗位的关联度，行业背景是否匹配
3. 技能匹配度：核心技能是否满足JD要求，技术栈是否匹配

## 评分标准
- 90%-100%：高度匹配，期望职位或最近职位与JD完全一致，经验丰富
- 70%-90%：较好匹配，职位类别相关，经验较为丰富
- 50%-70%：基本匹配，有一定关联性
- 30%-50%：部分匹配，需要进一步评估
- 0%-30%：不匹配

请返回JSON格式：
{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由（中文，50字以内）",
  "strengths": ["优势1", "优势2"],
  "weaknesses": ["不足1", "不足2"]
}`,

  work_experience: `你是一位资深HR。请深度分析候选人的工作经验与岗位的匹配度。

## 岗位要求
- 职位: {job_name}
- 经验要求: {work_year_req}
- 岗位描述: {job_desc}

## 候选人工作经历
{work_history}

## 评估要求
请从以下维度评分（满分{max_score}分）：
1. 工作年限（35%）：是否符合要求年限，年限越长分数越高
2. 职位匹配度（35%）：历史职位与目标职位的匹配度，考虑职业发展轨迹
3. 项目质量（30%）：项目的复杂度、成果、技术含量、团队规模

## 评分标准
- 90%-100%：经验丰富且高度匹配，有成功项目案例
- 70%-90%：经验较好，基本匹配
- 50%-70%：经验一般，部分匹配
- 30%-50%：经验不足，匹配度低
- 0%-30%：不匹配

请返回JSON格式：
{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由（中文，100字以内）",
  "trajectory": "职业轨迹（上升/平稳/转型/下降）",
  "highlight": "最亮眼的一段经历（50字以内）"
}`,

  hard_skills: `你是一位技术面试官。请评估候选人的硬技能与岗位的匹配度。

## 岗位要求
- 职位: {job_name}
- 核心技能: {job_keywords}
- 岗位描述: {job_desc}

## 候选人技能
- 技能标签: {skills}
- 证书: {certificates}
- 个人标签: {labels}

## 评估要求
请从以下维度评分（满分{max_score}分）：
1. 技能栈匹配度（75%）：核心技能是否满足JD要求，技术栈是否匹配
2. 技能深度（25%）：技能掌握程度、项目应用情况、技术深度

## 加分项
- 如果有相关证书（如电工证、消防证等），额外加分（已在总分中体现）

## 评分标准
- 90%-100%：技能栈完全匹配，掌握程度高
- 70%-90%：技能栈基本匹配，掌握程度较好
- 50%-70%：部分技能匹配，掌握程度一般
- 30%-50%：技能匹配度较低
- 0%-30%：不匹配

请返回JSON格式：
{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由（中文，80字以内）",
  "strengths": ["优势技能1", "优势技能2"],
  "weaknesses": ["缺失技能1", "缺失技能2"]
}`,
}

const SAMPLE_RESUMES = [
  {
    name: '张三', id: 'abc123def456', age: 32, work_year: '8年',
    degree: '本科', school: '上海交通大学 安全工程', area: '上海浦东',
    recent: '上海卓越物业 - 安全管理主管', expect: '安全管理主管/项目经理',
    salary: '15K-20K', expect_area: '上海',
    history: '1. 上海卓越物业 | 安全管理主管/项目经理 | 2018.01~至今\n   工作内容: 负责公司/园区的安全巡查，确保安全生产运行\n2. 上海保安公司 | 安保队长 | 2015.03~2017.12\n   工作内容: 带领保安人员，日常维护秩序',
    skills: '安全管理, 消防管理, 设备维护, 应急处理',
    labels: '安全管理, 物业管理', certificates: '安全员资格证',
  },
  {
    name: '李四', id: 'xyz789ghi012', age: 27, work_year: '4年',
    degree: '大专', school: '上海城建职业学院 物业管理', area: '上海徐汇',
    recent: '上海万科物业 - 安保主管', expect: '安全管理主管',
    salary: '12K-16K', expect_area: '上海',
    history: '1. 上海万科物业 | 安保主管 | 2021.06~至今\n   工作内容: 负责小区安保团队管理\n2. 上海绿城物业 | 安保员 | 2020.03~2021.05\n   工作内容: 日常巡逻、门岗管理',
    skills: '物业管理, 团队管理, 安全巡查',
    labels: '物业管理', certificates: '无',
  },
]

function buildFullPreview(): string {
  const jtMax = dimensions.find(d => d.id === 'job_title')?.max_score || 28
  const weMax = dimensions.find(d => d.id === 'work_experience')?.max_score || 28
  const hsMax = dimensions.find(d => d.id === 'hard_skills')?.max_score || 20

  const jtH = Math.round(jtMax * 0.9), jtMH = Math.round(jtMax * 0.7), jtM = Math.round(jtMax * 0.5), jtL = Math.round(jtMax * 0.3)
  const weH = Math.round(weMax * 0.9), weMH = Math.round(weMax * 0.7), weM = Math.round(weMax * 0.5), weL = Math.round(weMax * 0.3)
  const hsH = Math.round(hsMax * 0.9), hsMH = Math.round(hsMax * 0.7), hsM = Math.round(hsMax * 0.5), hsL = Math.round(hsMax * 0.3)

  const jobName = '安全管理主管'
  const jobDesc = '负责公司/园区的安全巡查，确保安全生产运行。要求25-45岁，持有安全员资格证。'
  const jobKeywords = '安全管理, 安全巡查, 消防管理'

  let mandatorySection = ''
  const enabledRules = Object.entries(mandatoryRules.value).filter(([, r]) => r.enabled) as [string, MandatoryRule][]
  const rule = enabledRules.length > 0 ? enabledRules[0][1] : null
  const certs = rule?.ai_required_checks?.certificates
  const skills = rule?.ai_required_checks?.skills
  const hasMandatory = !!(certs?.enabled && certs.items?.length) || !!(skills?.enabled && skills.items?.length)
  if (hasMandatory) {
    const certText = certs?.enabled && certs.items?.length ? certs.items.map((c: string) => `- ${c}`).join('\n') : '- 无要求'
    const skillText = skills?.enabled && skills.items?.length ? skills.items.map((s: string) => `- ${s}`).join('\n') : '- 无要求'
    mandatorySection = `\n## 强制规则检查\n\n### 必须证书\n${certText}\n\n### 必须技能\n${skillText}\n\n**重要提示**：\n- 上述强制要求为该岗位的必检项\n- 证书检查：候选人在工作经历、技能标签中明确提及持有该证书，或使用了相关技能，视为满足\n- 技能检查：候选人在工作经历中展示了该技能，或在技能标签中包含该技能，视为满足\n- 关键词匹配即可，不需要完全一致\n`
  }

  let resumesText = ''
  for (const [idx, r] of SAMPLE_RESUMES.entries()) {
    const n = idx + 1
    resumesText += `### 候选人${n}：${r.name}（ID: ${r.id}）\n- 年龄: ${r.age} | 工龄: ${r.work_year} | 学历: ${r.degree} | 现居: ${r.area}\n- 学校: ${r.school}\n- 最近职位: ${r.recent}\n- 期望职位: ${r.expect}\n- 期望薪资: ${r.salary}\n- 期望地点: ${r.expect_area}\n- 工作经历:\n${r.history}\n- 技能标签: ${r.skills}\n- 个人标签: ${r.labels}${r.certificates !== '无' ? `\n- 证书: ${r.certificates}` : ''}\n\n`
  }

  return `你是一位资深招聘专家。请批量评估以下${SAMPLE_RESUMES.length}位候选人与岗位的匹配度。

## 岗位信息
- 职位名称: ${jobName}
- 职位描述: ${jobDesc}
- 核心要求: ${jobKeywords}
${mandatorySection}
## 候选人名单
${resumesText}
## 评估任务
${hasMandatory ? `### 任务1：强制规则检查\n请检查每位候选人是否满足强制要求：\n- **必须证书**：是否持有或使用过相关证书\n- **必须技能**：是否掌握相关技能\n\n` : ''}### ${hasMandatory ? '任务2' : '任务'}：维度评分
请对每位候选人的以下三个维度进行评分：

### 维度1：岗位匹配度（满分${jtMax}分）
请从以下子维度评分：
- 期望职位/最近职位与目标岗位的匹配度
- 职业发展路径的连贯性和合理性
- 行业背景的相关性
- 核心技能是否满足JD要求

**评分标准**：
- ${jtH}-${jtMax}分：高度匹配
- ${jtMH}-${jtH}分：较好匹配
- ${jtM}-${jtMH}分：基本匹配
- ${jtL}-${jtM}分：部分匹配
- 0-${jtL}分：不匹配

---

### 维度2：工作经验（满分${weMax}分）
请从以下子维度评分：
- 工作年限（满分${Math.round(weMax * 0.35)}分）：是否符合要求年限
- 职位匹配度（满分${Math.round(weMax * 0.35)}分）：历史职位与目标职位的匹配度
- 项目质量（满分${Math.round(weMax * 0.3)}分）：项目的复杂度、成果、技术含量

**评分标准**：
- ${weH}-${weMax}分：经验丰富且高度匹配
- ${weMH}-${weH}分：经验较好，基本匹配
- ${weM}-${weMH}分：经验一般，部分匹配
- ${weL}-${weM}分：经验不足，匹配度低
- 0-${weL}分：不匹配

---

### 维度3：硬技能（满分${hsMax}分）
请从以下子维度评分：
- 技能栈匹配度（满分${Math.round(hsMax * 0.75)}分）：核心技能是否满足JD要求
- 技能深度（满分${Math.round(hsMax * 0.25)}分）：技能掌握的深度和广度

**评分标准**：
- ${hsH}-${hsMax}分：技能栈完全匹配，掌握程度高
- ${hsMH}-${hsH}分：技能栈基本匹配，掌握程度较好
- ${hsM}-${hsMH}分：部分技能匹配，掌握程度一般
- ${hsL}-${hsM}分：技能匹配度较低
- 0-${hsL}分：不匹配

---

## 返回格式
请严格按以下JSON格式返回（不要添加markdown标记）：
{
  "results": [
    {
      "resume_id": "候选人1的encryptUserId",${hasMandatory ? `\n      "mandatory_check": {\n        "certificates_met": true/false,\n        "skills_met": true/false,\n        "missing_certificates": ["缺失的证书"],\n        "missing_skills": ["缺失的技能"]\n      },` : ''}
      "job_title": {
        "score": 数字(0-${jtMax}),
        "analysis": "评分理由",
        "strengths": ["优势1", "优势2"],
        "weaknesses": ["不足1", "不足2"]
      },
      "work_experience": {
        "score": 数字(0-${weMax}),
        "analysis": "评分理由(100字以内)",
        "trajectory": "上升/平稳/转型/下降",
        "highlight": "最亮眼经历(50字以内)"
      },
      "hard_skills": {
        "score": 数字(0-${hsMax}),
        "analysis": "评分理由(80字以内)",
        "strengths": ["优势技能1", "优势技能2"],
        "weaknesses": ["缺失技能1", "缺失技能2"]
      }
    }
  ]
}

**注意**：
1. 确保每个候选人的resume_id准确对应
${hasMandatory ? '2. 如果没有强制要求，certificates_met和skills_met都返回true，missing数组为空\n' : ''}3. 直接返回JSON，不要包含\`\`\`标记`
}

function resetPrompts() {
  for (const key of Object.keys(DEFAULT_PROMPTS)) {
    aiConfig.prompts[key as keyof typeof aiConfig.prompts] = DEFAULT_PROMPTS[key]
  }
}

function resetSystem() {
  applyRules(DEFAULT_RULES)
}

const totalMaxScore = computed(() => {
  return dimensions.filter(d => d.enabled).reduce((sum, d) => sum + (d.max_score || 0), 0)
})

function syncWeights() {
  const total = dimensions.reduce((s, d) => s + (d.max_score || 0), 0)
  if (total === 0) return
  for (const d of dimensions) {
    d.weight = Math.round((d.max_score / total) * 1000) / 1000
  }
}

async function saveSystem() {
  const total = totalMaxScore.value
  if (total !== 100) {
    const proceed = confirm(`当前总分为 ${total} 分（需为100分），保存后评分将按 ${total} 分制计算。\n\n是否继续保存？`)
    if (!proceed) return
  }
  saving.value = true
  try {
    syncWeights()
    const payload = {
      version: '2.0',
      dimensions: dimensions.map(d => ({ ...d, params: { ...d.params } })),
      grades: { ...grades },
    }
    await updateSetting('scoring_rules', payload)
    toast.show('系统评分配置已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

async function saveAI() {
  saving.value = true
  try {
    const currentRules: any = (await getSetting('scoring_rules')) || { ...DEFAULT_RULES }
    currentRules.ai_config = { ...aiConfig, prompts: { ...aiConfig.prompts } }
    await updateSetting('scoring_rules', currentRules)
    toast.show('AI 提示词已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

const PARAMS_WITH_ABSOLUTE_SCORES: Record<string, string[]> = {
  job_title: ['expect_work_func', 'recent_func_type', 'work_func', 'missing'],
  work_experience: ['position_max', 'industry_max'],
  hard_skills: ['jaccard_weight'],
  salary: ['default'],
  location: ['exact', 'current_location', 'same_province', 'missing'],
  age: ['perfect_range', 'slightly_over'],
}

const DEFAULT_DIM_MAX: Record<string, number> = {}
for (const d of DEFAULT_RULES.dimensions) {
  DEFAULT_DIM_MAX[d.id] = d.max_score
}

watch(
  () => dimensions.map(d => d.max_score),
  (newVals, oldVals) => {
    for (let i = 0; i < dimensions.length; i++) {
      const oldMax = oldVals?.[i]
      const newMax = newVals[i]
      if (oldMax == null || newMax == null || oldMax === newMax || oldMax === 0) continue
      const dim = dimensions[i]
      const paramKeys = PARAMS_WITH_ABSOLUTE_SCORES[dim.id]
      if (!paramKeys) continue
      const ratio = newMax / oldMax
      for (const key of paramKeys) {
        const val = dim.params[key]
        if (typeof val === 'number') {
          dim.params[key] = Math.round(val * ratio * 100) / 100
        }
      }
    }
    syncWeights()
  },
)

onMounted(loadConfig)
</script>
