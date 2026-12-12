import { get } from './client'
import type { RecommendResponse } from '@/types'

/** GET /api/recommend?k=6&explore=false */
export function fetchRecommend(k = 6, explore = false) {
  return get<RecommendResponse>('/recommend', { params: { k, explore } })
}