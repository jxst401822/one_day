/** 与后端 §5.3 / §6.3 对应的菜品类型（snake_case，不做转换） */
import type { Tasting } from './tasting'

/** 菜品摘要：搜索 / 相似菜 / 推荐 / 菜系代表菜共用的卡片字段 */
export interface DishSummary {
  dish_id: string
  name_zh: string
  cuisine_name: string
  country: string
  flavor_tags: string[]
  difficulty: number | null
  image_url: string | null
  tasted?: boolean
  name_en?: string
  cuisine_id?: string
  country_en?: string
  category?: string
  description_zh?: string
}

/** 完整菜品（GET /api/dishes/{dish_id}，不返回 embedding） */
export interface Dish {
  dish_id: string
  name_zh: string
  name_en: string
  cuisine_id: string
  cuisine_name: string
  country: string
  country_en: string
  category: string
  description_zh: string
  ingredients_raw: string[]
  ingredients: string[]
  ingredients_main: string[]
  ingredient_count_main: number
  steps: string[]
  flavor_tags: string[]
  difficulty: number | null
  image_url: string | null
  source: string
  source_url: string | null
  verified: boolean
  embedding_text?: string
}

/** GET /api/dishes/{dish_id} 响应：完整菜品 + tasted + my_tastings */
export interface DishDetail extends Dish {
  tasted: boolean
  my_tastings: Tasting[]
}