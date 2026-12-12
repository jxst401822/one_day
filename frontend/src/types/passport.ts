/** 与后端 §6.7 对应的美食护照看板类型（snake_case，不做转换） */

export interface EightMajorProgress {
  unlocked: string[]
  locked: string[]
}

export interface CountryStat {
  country: string
  country_en: string
  count: number
  avg_rating: number
}

export interface CuisineStat {
  cuisine_id: string
  cuisine_name: string
  count: number
}

export interface FlavorStat {
  flavor: string
  count: number
}

export interface MonthStat {
  month: string
  count: number
}

export interface TopRated {
  dish_name: string
  rating: number
}

export interface PassportStats {
  total_tastings: number
  distinct_dishes: number
  countries_unlocked: number
  countries_total: number
  cuisines_unlocked: number
  cuisines_total: number
  eight_major: EightMajorProgress
  by_country: CountryStat[]
  by_cuisine: CuisineStat[]
  by_flavor: FlavorStat[]
  by_month: MonthStat[]
  top_rated: TopRated[]
}