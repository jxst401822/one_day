/** 与后端 §6.5 对应的冰箱做菜类型（snake_case，不做转换） */

export interface FridgeRequest {
  ingredients: string[]
  max_missing: number
  size: number
}

export interface FridgeItem {
  dish_id: string
  name_zh: string
  matched: string[]
  missing: string[]
  coverage: number
  cuisine_name: string
}

export interface FridgeResponse {
  normalized_input: string[]
  items: FridgeItem[]
}