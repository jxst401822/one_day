/** 与后端 §5.4 / §6.2 对应的菜系类型（snake_case，不做转换） */

export interface CuisineLocation {
  lat: number
  lon: number
}

export interface Cuisine {
  cuisine_id: string
  name_zh: string
  name_en: string
  country: string
  country_en: string
  region: string
  tags: string[]
  flavor_tags: string[]
  origin_story: string
  signature_dishes: string[]
  location: CuisineLocation | null
  source: string
  verified: boolean
  /** GET /api/cuisines 附带：库内菜品数 */
  dish_count: number
  /** GET /api/cuisines 附带：该菜系是否已打卡 */
  tasted: boolean
}

/** GET /api/cuisines/{cuisine_id}：菜系详情 + 代表菜列表（前 12） */
export interface CuisineDetail extends Cuisine {
  dishes: import('./dish').DishSummary[]
}