/** 与后端 §6.8 对应的推荐类型（snake_case，不做转换） */
import type { DishSummary } from './dish'

export type RecommendStrategy = 'profile' | 'cold_start'

export interface RecommendItem extends DishSummary {
  reason: string
  anchor_dish_id: string | null
  similarity: number
}

export interface RecommendResponse {
  strategy: RecommendStrategy
  items: RecommendItem[]
}