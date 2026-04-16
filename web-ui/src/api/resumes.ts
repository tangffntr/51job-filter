import { http } from '../lib/http'
import type { Resume, PaginatedResponse, ApiResponse, ResumeListParams } from '../types'

export function getResumes(params: ResumeListParams) {
  const query: Record<string, string> = {}
  if (params.page) query.page = String(params.page)
  if (params.page_size) query.page_size = String(params.page_size)
  if (params.job_id) query.job_id = params.job_id
  if (params.grade) query.grade = params.grade
  if (params.grade_source) query.grade_source = params.grade_source
  if (params.keyword) query.keyword = params.keyword
  if (params.sort_by) query.sort_by = params.sort_by
  if (params.sort_order) query.sort_order = params.sort_order
  if (params.active_type) query.active_type = params.active_type
  if (params.created_after) query.created_after = params.created_after

  return http.get<ApiResponse<PaginatedResponse<Resume>>>('/api/resumes', query)
    .then(res => res.data)
}

export function getResume(id: string) {
  return http.get<ApiResponse<Resume>>(`/api/resumes/${id}`)
    .then(res => res.data)
}

export function deleteResume(id: string) {
  return http.delete<void>(`/api/resumes/${id}`)
}

export function deleteResumes(ids: string[]) {
  return http.post<void>('/api/resumes/batch-delete', { ids })
}

export function reScoreResumes(jobId?: string) {
  const params = jobId ? `?job_id=${encodeURIComponent(jobId)}` : ''
  return http.post<{ code: number; message: string; data: { scored: number; total: number } }>(`/api/resumes/re-score${params}`)
}

export function aiScoreBatch(resumeIds: number[]) {
  return http.post<{ code: number; message: string; data: { total: number; scored: number; errors: string[] } }>('/api/resumes/ai-score-batch', { resume_ids: resumeIds })
}
