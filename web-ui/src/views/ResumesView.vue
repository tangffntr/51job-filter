<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between">
      <div class="flex items-center gap-3">
        <h2 class="text-xl font-bold text-gray-800">简历管理</h2>
        <span v-if="selectedIds.length > 0" class="inline-flex items-center gap-1.5 px-2 py-0.5 bg-primary-50 text-primary-700 rounded-full text-xs font-medium">
          已选 {{ selectedIds.length }}
          <button @click="selectedIds = []" class="text-primary-400 hover:text-primary-600 ml-0.5">&times;</button>
        </span>
      </div>
      <div class="flex items-center gap-2">
        <div class="flex items-center gap-1.5 mr-2">
          <input
            v-model="keyword"
            @keyup.enter="handleSearch"
            type="text"
            placeholder="搜索姓名、公司、职位..."
            class="w-52 px-2.5 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
          />
          <button @click="handleSearch" class="px-3 py-1.5 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors">搜索</button>
          <button v-if="hasActiveFilters" @click="clearAllFilters" class="px-2 py-1.5 text-xs text-gray-500 hover:text-red-500 transition-colors" title="清除所有筛选">重置</button>
        </div>
        <button @click="handleReScore" :disabled="reScoring" class="px-3 py-1.5 text-xs border border-gray-300 text-gray-600 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50">
          {{ reScoring ? '打分中...' : '重打分' }}
        </button>
        <button @click="handleBatchAiScore" :disabled="aiScoring || selectedIds.length === 0" class="px-3 py-1.5 text-xs border border-purple-300 text-purple-700 rounded-lg hover:bg-purple-50 transition-colors disabled:opacity-40">
          {{ aiScoring ? 'AI打分中...' : 'AI打分' }}
        </button>
        <button @click="handleAddToGreetingQueue" :disabled="selectedIds.length === 0" class="px-3 py-1.5 text-xs border border-emerald-300 text-emerald-700 rounded-lg hover:bg-emerald-50 transition-colors disabled:opacity-40">
          添加到招呼队列
        </button>
        <button @click="handleBatchDelete" :disabled="selectedIds.length === 0" class="px-3 py-1.5 text-xs border border-red-300 text-red-600 rounded-lg hover:bg-red-50 transition-colors disabled:opacity-40">
          批量删除
        </button>
      </div>
    </div>

    <div class="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div v-if="loading" class="flex justify-center py-20">
        <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      </div>

      <div v-else-if="resumes.length === 0" class="text-center py-20 text-gray-400">
        <svg class="w-16 h-16 mx-auto mb-4 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <p>暂无简历数据</p>
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="bg-gray-50 border-b border-gray-100">
              <th class="py-2.5 px-4 text-left w-10">
                <input type="checkbox" :checked="isAllSelected" @change="toggleSelectAll" class="rounded border-gray-300 text-primary-600 focus:ring-primary-500" />
              </th>
              <th class="py-2.5 px-4 text-left text-gray-500 font-medium">
                <div class="flex items-center gap-0.5">姓名</div>
              </th>
              <th class="py-2.5 px-4 text-left text-gray-500 font-medium hidden xl:table-cell">用户ID</th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">
                <ColHeader title="系统评分" :sort="getSortIcon('total_score')" @sort-asc="setSort('total_score','asc')" @sort-desc="setSort('total_score','desc')" />
              </th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">
                <ColHeader title="AI评分" :sort="getSortIcon('ai_total_score')" @sort-asc="setSort('ai_total_score','asc')" @sort-desc="setSort('ai_total_score','desc')" />
              </th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">
                <ColFilterMenu
                  title="等级" :sort="getSortIcon('total_score')"
                  :filter-value="filters.grade" filter-type="select"
                  :filter-options="[{value:'S',label:'S - 优秀'},{value:'A',label:'A - 良好'},{value:'B',label:'B - 一般'},{value:'C',label:'C - 较差'},{value:'D',label:'D - 不匹配'}]"
                  :show-grade-source="true" :grade-source="filters.grade_source"
                  @sort-asc="setSort('total_score','asc')" @sort-desc="setSort('total_score','desc')"
                  @filter="f => { filters.grade = f; currentPage = 1; loadData() }"
                  @grade-source-change="(v: string) => { filters.grade_source = v as 'system' | 'ai'; currentPage = 1; loadData() }"
                  @clear-filter="() => { filters.grade = ''; currentPage = 1; loadData() }"
                />
              </th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">强制规则</th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">
                <ColFilterMenu
                  title="岗位" :sort="getSortIcon('job_name')"
                  :filter-value="filters.job_id" filter-type="select"
                  :filter-options="jobFilterOptions"
                  @sort-asc="setSort('job_name','asc')" @sort-desc="setSort('job_name','desc')"
                  @filter="f => { filters.job_id = f; currentPage = 1; loadData() }"
                  @clear-filter="() => { filters.job_id = ''; currentPage = 1; loadData() }"
                />
              </th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium hidden lg:table-cell">学历</th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium hidden lg:table-cell">经验</th>
              <th class="py-2.5 px-4 text-left text-gray-500 font-medium hidden xl:table-cell">公司</th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">
                <ColFilterMenu
                  title="活跃状态" :sort="getSortIcon('active_type')"
                  :filter-value="filters.active_type" filter-type="select"
                  :filter-options="activeTypeOptions"
                  @sort-asc="setSort('active_type','asc')" @sort-desc="setSort('active_type','desc')"
                  @filter="f => { filters.active_type = f; currentPage = 1; loadData() }"
                  @clear-filter="() => { filters.active_type = ''; currentPage = 1; loadData() }"
                />
              </th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">
                <ColFilterMenu
                  title="采集时间" :sort="getSortIcon('created_at')"
                  :filter-value="filters.created_after" filter-type="select"
                  :filter-options="[{value:'today',label:'今天'},{value:'3d',label:'近3天'},{value:'7d',label:'近7天'},{value:'30d',label:'近30天'}]"
                  @sort-asc="setSort('created_at','asc')" @sort-desc="setSort('created_at','desc')"
                  @filter="f => { filters.created_after = f; currentPage = 1; loadData() }"
                  @clear-filter="() => { filters.created_after = ''; currentPage = 1; loadData() }"
                />
              </th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">打招呼</th>
              <th class="py-2.5 px-4 text-center text-gray-500 font-medium">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="resume in resumes"
              :key="resume.id"
              :class="['border-b border-gray-50 hover:bg-gray-50 transition-colors', selectedIds.includes(resume.id) ? 'bg-primary-50/40' : '']"
            >
              <td class="py-3 px-4" @click.stop>
                <input type="checkbox" :checked="selectedIds.includes(resume.id)" @change="toggleSelect(resume.id)" class="rounded border-gray-300 text-primary-600 focus:ring-primary-500" />
              </td>
              <td class="py-3 px-4 font-medium text-gray-800">{{ resume.user_name || '-' }}</td>
              <td class="py-3 px-4 text-gray-500 text-xs font-mono hidden xl:table-cell">{{ resume.encrypt_user_id || '-' }}</td>
              <td class="py-3 px-4 text-center">
                <ScoreBadge :score="resume.score" :grade="getGradeFromScore(resume.score)" />
              </td>
              <td class="py-3 px-4 text-center">
                <template v-if="resume.ai_score?.enabled">
                  <span :class="['inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold', getGradeColor(resume.ai_score.grade)]">
                    {{ resume.ai_score.grade }} {{ resume.ai_score.total_score }}
                  </span>
                </template>
                <span v-else class="text-gray-400">-</span>
              </td>
              <td class="py-3 px-4 text-center">
                <span :class="['inline-flex items-center px-2 py-0.5 rounded-full text-xs font-bold', getGradeColor(displayGrade(resume))]">
                  {{ displayGrade(resume) }}
                </span>
              </td>
              <td class="py-3 px-4 text-center">
                <template v-if="getMandatoryStatus(resume) === 'pass'">
                  <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-green-100 text-green-700">通过</span>
                </template>
                <template v-else-if="getMandatoryStatus(resume) === 'fail'">
                  <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-red-100 text-red-700" :title="getMandatoryReason(resume)">不通过</span>
                </template>
                <template v-else>
                  <span class="text-gray-400 text-xs">-</span>
                </template>
              </td>
              <td class="py-3 px-4 text-gray-600 truncate max-w-[150px]">{{ resume.job_name }}</td>
              <td class="py-3 px-4 text-center text-gray-600 hidden lg:table-cell">{{ resume.degree }}</td>
              <td class="py-3 px-4 text-center text-gray-600 hidden lg:table-cell">{{ resume.work_year }}</td>
              <td class="py-3 px-4 text-gray-600 truncate max-w-[120px] hidden xl:table-cell">{{ resume.recent_company }}</td>
              <td class="py-3 px-4 text-center">
                <span v-if="resume.active_type" :class="['inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium', activeTypeColor(resume.active_type)]">{{ resume.active_type }}</span>
                <span v-else class="text-gray-400 text-xs">-</span>
              </td>
              <td class="py-3 px-4 text-center text-gray-500 text-xs whitespace-nowrap">{{ formatTime(resume.created_at) }}</td>
              <td class="py-3 px-4 text-center">
                <span v-if="resume.greeted" class="text-green-600 text-xs">✓ 已招呼</span>
                <span v-else class="text-gray-400 text-xs">-</span>
              </td>
              <td class="py-3 px-4 text-center" @click.stop>
                <button @click="handleView(resume)" class="text-primary-600 hover:text-primary-700 text-xs font-medium mr-2">查看</button>
                <button @click="handleDelete(resume.id)" class="text-red-500 hover:text-red-600 text-xs font-medium">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="px-4 py-3 border-t border-gray-100 flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="text-xs text-gray-500">每页</span>
          <select v-model.number="pageSize" @change="changePageSize" class="px-2 py-1 border border-gray-300 rounded text-xs focus:ring-1 focus:ring-primary-500 outline-none">
            <option :value="20">20</option>
            <option :value="50">50</option>
            <option :value="100">100</option>
            <option :value="200">200</option>
          </select>
          <span class="text-xs text-gray-500">条</span>
        </div>
        <div v-if="totalPages > 1" class="flex-1">
          <Pagination v-model:currentPage="currentPage" :total-pages="totalPages" :total="total" @update:current-page="loadData" />
        </div>
        <span v-else class="text-xs text-gray-400">共 {{ total }} 条</span>
      </div>
    </div>

    <ResumeDetailModal :visible="showDetail" :resume="currentResume" @close="showDetail = false" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import type { Resume, Job } from '../types'
import { getGradeFromScore, getGradeColor } from '../types'
import { getResumes, deleteResume, deleteResumes, reScoreResumes, aiScoreBatch } from '../api/resumes'
import { addToQueue, getGreetingTemplates } from '../api/greetingQueue'
import { useToast } from '../composables/toast'
import { getJobs } from '../api/jobs'
import ScoreBadge from '../components/ScoreBadge.vue'
import Pagination from '../components/Pagination.vue'
import ResumeDetailModal from '../components/ResumeDetailModal.vue'
import ColFilterMenu from '../components/ColFilterMenu.vue'
import ColHeader from '../components/ColHeader.vue'

const resumes = ref<Resume[]>([])
const jobs = ref<Job[]>([])
const loading = ref(false)
const currentPage = ref(1)
const total = ref(0)
const totalPages = ref(1)
const pageSize = ref(20)
const keyword = ref('')
const selectedIds = ref<number[]>([])
const showDetail = ref(false)
const currentResume = ref<Resume | null>(null)
const reScoring = ref(false)
const aiScoring = ref(false)
const toast = useToast()

const filters = ref({
  job_id: '',
  grade: '',
  grade_source: 'system' as 'system' | 'ai',
  active_type: '',
  created_after: '',
  sort: 'total_score_desc',
})

const activeTypeOptions = [
  { value: '当前在线', label: '当前在线' },
  { value: '刚刚活跃', label: '刚刚活跃' },
  { value: '1小时前活跃', label: '1小时前活跃' },
  { value: '24小时内活跃', label: '24小时内活跃' },
  { value: '3日内活跃', label: '3日内活跃' },
  { value: '7日内活跃', label: '7日内活跃' },
  { value: '30日内活跃', label: '30日内活跃' },
]

const jobFilterOptions = computed(() => {
  return jobs.value.map(j => ({ value: String(j.job_id || j.id), label: j.job_name }))
})

const hasActiveFilters = computed(() => {
  const f = filters.value
  return f.job_id || f.grade || f.active_type || f.created_after || f.sort !== 'total_score_desc' || keyword.value
})

const isAllSelected = computed(() => {
  return resumes.value.length > 0 && resumes.value.every(r => selectedIds.value.includes(r.id))
})

function displayGrade(resume: Resume): string {
  if (resume.ai_score?.enabled && resume.ai_score?.grade) return resume.ai_score.grade
  return getGradeFromScore(resume.score)
}

function getSortIcon(field: string): 'asc' | 'desc' | 'none' {
  const s = filters.value.sort
  if (s === field + '_asc') return 'asc'
  if (s === field + '_desc') return 'desc'
  return 'none'
}

function setSort(field: string, order: 'asc' | 'desc') {
  filters.value.sort = field + '_' + order
  currentPage.value = 1
  loadData()
}

function clearAllFilters() {
  filters.value = { job_id: '', grade: '', grade_source: 'system', active_type: '', created_after: '', sort: 'total_score_desc' }
  keyword.value = ''
  currentPage.value = 1
  loadData()
}

function changePageSize() {
  currentPage.value = 1
  loadData()
}

async function loadData() {
  loading.value = true
  try {
    const sortParts = filters.value.sort.split('_')
    const sortOrder = sortParts.pop()!
    const sortBy = sortParts.join('_')
    const data = await getResumes({
      page: currentPage.value,
      page_size: pageSize.value,
      job_id: filters.value.job_id || undefined,
      grade: filters.value.grade || undefined,
      grade_source: filters.value.grade_source,
      keyword: keyword.value || undefined,
      sort_by: sortBy,
      sort_order: sortOrder as 'asc' | 'desc',
      active_type: filters.value.active_type || undefined,
      created_after: buildCreatedAfter(filters.value.created_after),
    })
    resumes.value = data.items
    total.value = data.total
    totalPages.value = data.pages
  } catch (e) {
    console.error('加载简历失败:', e)
  } finally {
    loading.value = false
  }
}

async function loadJobs() {
  try {
    const res = await getJobs()
    jobs.value = (res.data || []) as any
  } catch (e) {
    console.error('加载岗位失败:', e)
  }
}

function handleSearch() {
  currentPage.value = 1
  loadData()
}

function toggleSelect(id: number) {
  const idx = selectedIds.value.indexOf(id)
  if (idx >= 0) selectedIds.value.splice(idx, 1)
  else selectedIds.value.push(id)
}

function toggleSelectAll() {
  if (isAllSelected.value) {
    selectedIds.value = []
  } else {
    selectedIds.value = resumes.value.map(r => r.id)
  }
}

function handleView(resume: Resume) {
  currentResume.value = resume
  showDetail.value = true
}

async function handleDelete(id: number) {
  if (!confirm('确认删除该简历？')) return
  await deleteResume(String(id))
  toast.show('已删除', 'success')
  loadData()
}

async function handleBatchDelete() {
  if (!confirm(`确认删除 ${selectedIds.value.length} 条简历？`)) return
  await deleteResumes(selectedIds.value.map(String))
  toast.show(`已删除 ${selectedIds.value.length} 条简历`, 'success')
  selectedIds.value = []
  loadData()
}

async function handleAddToGreetingQueue() {
  if (selectedIds.value.length === 0) return
  const selected = resumes.value.filter(r => selectedIds.value.includes(r.id) && !r.greeted)
  if (selected.length === 0) {
    selectedIds.value = []
    return
  }
  const templates = await getGreetingTemplates()
  const items = selected.map(r => ({
    encrypt_user_id: r.encrypt_user_id,
    user_name: r.user_name || '',
    job_id: r.job_id || '',
    job_name: r.job_name || '',
    message: templates.by_job?.[r.job_id] || templates.default || '',
  }))
  try {
    const res = await addToQueue(items)
    const d = (res.data as any) ?? res
    const skipped = selectedIds.value.length - selected.length
    const parts = []
    if (d.added) parts.push(`已添加 ${d.added} 条`)
    if (d.skipped) parts.push(`跳过 ${d.skipped} 条（已在队列或已招呼）`)
    if (skipped) parts.push(`跳过 ${skipped} 条（已招呼）`)
    if (parts.length) toast.show(parts.join('，'), 'success')
    selectedIds.value = []
    loadData()
  } catch (e: any) {
    toast.show(e.message || '添加失败', 'error')
  }
}

async function handleReScore() {
  const msg = filters.value.job_id
    ? '确认重新打分？将根据当前评分规则重新计算该职位下所有简历的分数。'
    : '确认重新打分？将根据当前评分规则重新计算所有简历的分数。'
  if (!confirm(msg)) return
  reScoring.value = true
  try {
    const res = await reScoreResumes(filters.value.job_id || undefined)
    toast.show(`重新打分完成，已评分 ${res.data?.scored ?? 0} 份简历`, 'success')
    loadData()
  } catch (e: any) {
    toast.show(e.message || '重新打分失败', 'error')
  } finally {
    reScoring.value = false
  }
}

async function handleBatchAiScore() {
  if (selectedIds.value.length === 0) return
  if (!confirm(`确认对选中的 ${selectedIds.value.length} 份简历进行AI评分？`)) return
  aiScoring.value = true
  try {
    const res = await aiScoreBatch(selectedIds.value)
    const d = res.data || (res as any)
    const scored = d.scored ?? 0
    const errors: string[] = d.errors ?? []
    if (errors.length) {
      toast.show(`AI评分完成，成功 ${scored} 份，部分失败`, 'error')
    } else {
      toast.show(`AI评分完成，成功 ${scored} 份`, 'success')
    }
    selectedIds.value = []
    loadData()
  } catch (e: any) {
    toast.show(e.message || 'AI评分失败', 'error')
  } finally {
    aiScoring.value = false
  }
}

function buildCreatedAfter(val: string): string | undefined {
  if (!val) return undefined
  const now = new Date()
  if (val === 'today') {
    return new Date(now.getFullYear(), now.getMonth(), now.getDate()).toISOString()
  }
  const days: Record<string, number> = { '3d': 3, '7d': 7, '30d': 30 }
  const d = days[val]
  if (d) {
    return new Date(now.getTime() - d * 86400000).toISOString()
  }
  return undefined
}

function getMandatoryStatus(resume: Resume): 'pass' | 'fail' | 'none' {
  const aiMr = resume.ai_score?.mandatory_rules
  if (aiMr) {
    return aiMr.passed ? 'pass' : 'fail'
  }
  const sysPassed = resume.score?.mandatory_passed
  if (sysPassed === false) return 'fail'
  if (sysPassed === true) return 'pass'
  const sysMr = resume.score?.mismatch_reasons as string[] | undefined
  if (sysMr && sysMr.length > 0) return 'fail'
  if (resume.score?.total_score !== undefined && resume.score?.total_score !== null) return 'pass'
  return 'none'
}

function getMandatoryReason(resume: Resume): string {
  const aiMr = resume.ai_score?.mandatory_rules
  if (aiMr?.reason && aiMr.reason !== '通过') return aiMr.reason
  const sysMr = resume.score?.mismatch_reasons as string[] | undefined
  if (sysMr && sysMr.length > 0) return sysMr.join('；')
  return ''
}

function activeTypeColor(type: string): string {
  if (type === '当前在线') return 'bg-green-100 text-green-700'
  if (type === '刚刚活跃') return 'bg-green-100 text-green-700'
  if (type.includes('1小时')) return 'bg-emerald-100 text-emerald-700'
  if (type.includes('24小时')) return 'bg-blue-100 text-blue-700'
  if (type.includes('3日')) return 'bg-blue-100 text-blue-700'
  if (type.includes('7日')) return 'bg-yellow-100 text-yellow-700'
  if (type.includes('30日')) return 'bg-orange-100 text-orange-700'
  return 'bg-gray-100 text-gray-600'
}

function formatTime(iso: string | null): string {
  if (!iso) return '-'
  const d = new Date(iso)
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mi = String(d.getMinutes()).padStart(2, '0')
  return `${mm}-${dd} ${hh}:${mi}`
}

onMounted(() => {
  loadData()
  loadJobs()
})
</script>
