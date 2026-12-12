/** 与后端 §6.4 / §6.10 对应的混合搜索类型（snake_case，不做转换） */
import type { DishSummary } from './dish'

export type SearchMode = 'hybrid' | 'keyword' | 'semantic'

export interface SearchFilters {
  country: string[]
  cuisine_id: string[]
  flavor_tags: string[]
  exclude_flavor_tags: string[]
  max_difficulty: number | null
  only_untasted: boolean
}

export interface SearchRequest {
  q: string
  mode: SearchMode
  filters: SearchFilters
  page: number
  size: number
  explain: boolean
}

export interface SearchExplain {
  bm25_rank: number | null
  knn_rank: number | null
  rrf_score: number
}

export interface SearchItem extends DishSummary {
  tasted: boolean
  highlight: Record<string, string[]>
  score: number
  /** 仅 explain=true 时返回 */
  explain?: SearchExplain | null
}

export interface FacetBucket {
  key: string
  count: number
}

export interface SearchFacets {
  country: FacetBucket[]
  cuisine_name: FacetBucket[]
  flavor_tags: FacetBucket[]
}

/** F9 查询理解结果（ENABLE_QUERY_PARSER=true 时 parsed_query 非空） */
export interface ParsedQuery {
  semantic_query: string
  flavor_tags: string[]
  exclude_flavor_tags: string[]
  country: string[]
  max_difficulty: number | null
}

export interface SearchResponse {
  total: number
  parsed_query: ParsedQuery | null
  items: SearchItem[]
  facets: SearchFacets
}

export function emptyFilters(): SearchFilters {
  return {
    country: [],
    cuisine_id: [],
    flavor_tags: [],
    exclude_flavor_tags: [],
    max_difficulty: null,
    only_untasted: false
  }
}