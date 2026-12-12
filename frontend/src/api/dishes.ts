import { asList, get } from './client'
import type { DishDetail, DishSummary } from '@/types'

/** GET /api/dishes/{dish_id} → 完整菜品 + tasted + my_tastings */
export function fetchDish(dishId: string) {
  return get<DishDetail>(`/dishes/${encodeURIComponent(dishId)}`)
}

/** GET /api/dishes/{dish_id}/similar?k=6 → 向量相似菜（排除自身） */
export async function fetchSimilarDishes(dishId: string, k = 6): Promise<DishSummary[]> {
  const data = await get<unknown>(`/dishes/${encodeURIComponent(dishId)}/similar`, { params: { k } })
  return asList<DishSummary>(data)
}