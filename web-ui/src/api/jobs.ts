import { http } from '../lib/http'

export interface SkillCodeDetail {
  code: string
  value: string
  parentCode: string
  baseCode: string
  codeType: string | null
}

export interface SkillCodeDetail {
  code: string
  value: string
  parentCode: string
  baseCode: string
  codeType: string | null
}

export interface BackendJob {
  id: number
  job_id: string
  job_name: string
  co_name: string
  func_type: string
  func_code: string
  work_area: string
  degree_from: string
  work_year: string
  salary_from: number
  salary_to: number
  age_from: number
  age_to: number
  job_info: string
  job_welfare: string
  job_keywords: string
  work_address: string
  new_salary: string
  salary_factor: string
  chat_hruid: string
  job_status: string
  term_type: string
  uuid: string
  pskill_detail: SkillCodeDetail[]
  job_welf_detail: SkillCodeDetail[]
  raw_data: Record<string, unknown>
  resume_count: number
  matched_count: number
  greeted_count: number
  created_at: string
  updated_at: string
}

export function getJobs() {
  return http.get<{ code: number; message: string; data: BackendJob[] }>('/api/jobs')
}

export function getJob(id: number) {
  return http.get<{ code: number; message: string; data: BackendJob }>(`/api/jobs/${id}`)
    .then(res => res.data)
}

export function createJob(data: {
  job_name?: string
  co_name?: string
  job_id?: string
  func_type?: string
  func_code?: string
  work_area?: string
  degree_from?: string
  work_year?: string
  salary_from?: number
  salary_to?: number
  age_from?: number
  age_to?: number
  job_info?: string
  raw_data?: object
}) {
  return http.post<BackendJob>('/api/jobs', data)
}

export function updateJob(id: number, data: Partial<BackendJob>) {
  return http.put<BackendJob>(`/api/jobs/${id}`, data)
}

export function deleteJob(id: number) {
  return http.delete<void>(`/api/jobs/${id}`)
}

export function getJobResumes(jobId: number, page = 1, pageSize = 20) {
  return http.get(`/api/jobs/${jobId}/resumes`, {
    page: String(page),
    page_size: String(pageSize)
  })
}

export function aiScoreJob(jobId: number) {
  return http.post<{ code: number; message: string; data: { scored_count: number } }>(`/api/jobs/${jobId}/ai-score`)
}

export function reScoreJob(jobId: number) {
  return http.post<{ code: number; message: string; data: { scored: number; total: number } }>(`/api/jobs/${jobId}/re-score`)
}
