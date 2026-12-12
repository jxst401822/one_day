import { get } from './client'
import type { PassportStats } from '@/types'

/** GET /api/passport/stats */
export function fetchPassportStats() {
  return get<PassportStats>('/passport/stats')
}