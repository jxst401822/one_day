import { get } from './client'
import type { HealthResponse } from '@/types'

/** GET /api/health */
export function fetchHealth(silent = true) {
  return get<HealthResponse>('/health', { silent })
}