/** 与后端 §5.5 / §6.6 对应的品尝打卡类型（snake_case，不做转换） */

export interface Tasting {
  tasting_id: string
  user_id: string
  dish_id: string | null
  dish_name: string
  cuisine_id: string
  cuisine_name: string
  country: string
  country_en: string
  flavor_tags: string[]
  eaten_at: string
  city: string | null
  place: string | null
  rating: number
  note: string | null
  is_custom: boolean
  created_at: string
}

/** POST /api/tastings 请求体；PUT /api/tastings/{id} 同构 */
export interface TastingPayload {
  dish_id?: string
  dish_name?: string
  cuisine_id?: string
  eaten_at: string
  city?: string
  place?: string
  rating: number
  note?: string
}

/** GET /api/tastings 分页响应 */
export interface TastingListResponse {
  total: number
  items: Tasting[]
}

export interface TastingQuery {
  page?: number
  size?: number
  country?: string
  cuisine_id?: string
}