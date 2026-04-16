export interface User {
  username: string
  token: string
}

export interface ScoreDimension {
  name: string
  score: number
  maxScore: number
  weight: number
  analysis: string
}

export interface ResumeScore {
  scores?: Record<string, number>
  analysis?: Record<string, string>
  total?: number
  total_score?: number
  grade: string
  grade_desc?: string
  gradeDesc?: string
  mismatch_reasons?: string[]
  dimensions?: ScoreDimension[]
  [key: string]: unknown
}

export interface Resume {
  id: number
  encrypt_user_id: string
  user_name: string
  sex: string
  age: number
  work_year: string
  degree: string
  school: string
  major: string
  area: string
  expect_area: string
  expect_func: string
  expect_salary: string
  recent_company: string
  recent_position: string
  recent_industry: string
  skills: string[]
  labels: string[]
  is_active: string
  active_type: string
  job_id: string
  job_name: string
  source: string
  page_no: number
  score: ResumeScore | null
  greeted: boolean
  greeting_time: string | null
  created_at: string | null
  updated_at: string | null
  phone?: string
  email?: string
  self_evaluation?: string
  work_experience?: WorkExperience[]
  education_experience?: EducationExperience[]
  project_experience?: ProjectExperience[]
  ai_score?: AIScore | null
}

export interface WorkExperience {
  company: string
  position: string
  duration: string
  description?: string
}

export interface EducationExperience {
  school: string
  major: string
  degree: string
  duration: string
}

export interface ProjectExperience {
  name: string
  role?: string
  duration?: string
  description?: string
}

export interface ResumeListParams {
  page?: number
  page_size?: number
  job_id?: string
  grade?: string
  grade_source?: 'system' | 'ai'
  keyword?: string
  sort_by?: string
  sort_order?: 'asc' | 'desc'
  active_type?: string
  created_after?: string
}

export interface Job {
  id: number
  job_id: string
  job_name: string
  co_name: string
  resume_count: number
  matched_count: number
  greeted_count: number
  created_at: string
}

export interface Greeting {
  id: number
  encrypt_user_id: string
  user_name: string
  job_id: string
  job_name: string
  message: string
  status: string
  greeting_time: string | null
  created_at: string
}

export interface DashboardStats {
  total_resumes: number
  total_jobs: number
  total_greetings: number
  today_resumes: number
  today_jobs: number
  today_greetings: number
  ai_scored: number
  sys_avg_score: number
  ai_avg_score: number
  sys_matched: number
  ai_matched: number
  sys_grade_distribution: Record<string, number>
  ai_grade_distribution: Record<string, number>
  top_jobs: Array<{
    job_id: string
    job_name: string
    resume_count: number
    matched_count: number
    ai_matched_count: number
  }>
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

export interface ScoringDimension {
  id: string
  name: string
  weight: number
  max_score: number
  enabled: boolean
  params: Record<string, unknown>
}

export interface GradeThreshold {
  min: number
  max: number
  description: string
  color: string
}

export interface AIConfig {
  enabled: boolean
  provider: string
  api_base: string
  model: string
  api_key: string
  temperature: number
  max_tokens: number
  batch_size: number
  timeout: number
  max_retries: number
  cache_enabled: boolean
  mock_mode: boolean
  prompts: {
    job_title: string
    work_experience: string
    hard_skills: string
  }
}

export interface ScoringRules {
  version: string
  dimensions: ScoringDimension[]
  grades: Record<string, GradeThreshold>
  ai_config?: AIConfig
}

export interface Settings {
  backend_url?: string
  scoring_rules?: Record<string, unknown>
  mandatory_rules?: Record<string, unknown>
  greeting_template?: string
  [key: string]: unknown
}

export type Grade = 'S' | 'A' | 'B' | 'C' | 'D'

export const GRADE_COLORS: Record<Grade, string> = {
  S: 'bg-emerald-500 text-white',
  A: 'bg-green-500 text-white',
  B: 'bg-yellow-400 text-gray-900',
  C: 'bg-orange-500 text-white',
  D: 'bg-red-500 text-white',
}

export const GRADE_BAR_COLORS: Record<Grade, string> = {
  S: 'bg-emerald-500',
  A: 'bg-green-500',
  B: 'bg-yellow-400',
  C: 'bg-orange-500',
  D: 'bg-red-500',
}

export const GRADE_LABELS: Record<Grade, string> = {
  S: '优秀',
  A: '良好',
  B: '一般',
  C: '较差',
  D: '不匹配',
}

export function getGradeFromScore(score: ResumeScore | number | null): string {
  if (!score) return '-'
  if (typeof score === 'object' && score.grade) return score.grade
  if (typeof score === 'number') {
    if (score >= 85) return 'S'
    if (score >= 70) return 'A'
    if (score >= 55) return 'B'
    if (score >= 40) return 'C'
    return 'D'
  }
  return '-'
}

export function getGradeColor(grade: string): string {
  return GRADE_COLORS[grade as Grade] || 'bg-gray-400 text-white'
}

export function getGradeBarColor(grade: string): string {
  return GRADE_BAR_COLORS[grade as Grade] || 'bg-gray-400'
}

export function getGradeLabel(grade: string): string {
  return GRADE_LABELS[grade as Grade] || '未知'
}

export interface AIScoreDimension {
  score: number
  analysis: string
  method: string
  strengths?: string[]
  weaknesses?: string[]
  trajectory?: string
  highlight?: string
}

export interface AIScoreInsights {
  strengths: string[]
  weaknesses: string[]
  recommendation: string
}

export interface AIScore {
  enabled: boolean
  dimensions: Record<string, AIScoreDimension>
  total_score: number
  grade: string
  insights: AIScoreInsights
  metadata: {
    model: string
    provider: string
    timestamp: string
  }
  mandatory_rules?: {
    passed: boolean
    objective_passed: boolean
    ai_check_passed: boolean
    reason: string
  }
}

export interface MandatoryObjectiveFilters {
  degree: { enabled: boolean; min_degree: string; degree_code: string }
  age: { enabled: boolean; min_age: number; max_age: number }
  work_year: { enabled: boolean; min_work_years: number }
  gender: { enabled: boolean; required_gender: string }
}

export interface MandatoryAIChecks {
  certificates: { enabled: boolean; items: string[] }
  skills: { enabled: boolean; items: string[] }
}

export interface MandatoryRule {
  job_id: string
  job_name: string
  enabled: boolean
  objective_filters: MandatoryObjectiveFilters
  ai_required_checks: MandatoryAIChecks
}

export interface GreetingQueueItem {
  id: number
  encrypt_user_id: string
  user_name: string
  job_id: string
  job_name: string
  message: string
  status: 'pending' | 'sending' | 'success' | 'failed'
  error_msg: string
  greeting_time: string | null
  created_at: string | null
}

export interface GreetingQueueList {
  items: GreetingQueueItem[]
  total: number
  page: number
  page_size: number
  pages: number
  status_counts: Record<string, number>
}

export interface GreetingTemplates {
  default: string
  by_job: Record<string, string>
}
