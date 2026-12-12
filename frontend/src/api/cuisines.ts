import { asList, get } from './client'
import type { Cuisine, CuisineDetail } from '@/types'

/** GET /api/cuisines?country=&tag= → 菜系列表（含 dish_count / tasted） */
export async function fetchCuisines(params?: { country?: string; tag?: string }): Promise<Cuisine[]> {
  const data = await get<unknown>('/cuisines', { params })
  return asList<Cuisine>(data)
}

/** GET /api/cuisines/{cuisine_id} → 菜系详情 + 代表菜列表（前 12） */
export function fetchCuisineDetail(cuisineId: string) {
  return get<CuisineDetail>(`/cuisines/${encodeURIComponent(cuisineId)}`)
}