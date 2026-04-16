import { http } from '../lib/http'
import type { DashboardStats, ApiResponse } from '../types'

export function getDashboardStats() {
  return http.get<ApiResponse<DashboardStats>>('/api/dashboard/stats')
    .then(res => res.data)
}
