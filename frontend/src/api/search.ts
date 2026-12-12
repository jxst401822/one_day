import { post } from './client'
import type { SearchRequest, SearchResponse } from '@/types'

/** POST /api/search */
export function searchDishes(body: SearchRequest) {
  return post<SearchResponse>('/search', body)
}