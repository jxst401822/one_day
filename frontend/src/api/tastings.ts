import { del, get, post, put } from './client'
import type { Tasting, TastingListResponse, TastingPayload, TastingQuery } from '@/types'

/** POST /api/tastings */
export function createTasting(payload: TastingPayload) {
  return post<Tasting>('/tastings', payload)
}

/** GET /api/tastings?page=&size=&country=&cuisine_id=（按 eaten_at 倒序） */
export async function fetchTastings(query: TastingQuery = {}): Promise<TastingListResponse> {
  const data = await get<unknown>('/tastings', {
    params: { page: query.page ?? 1, size: query.size ?? 50, country: query.country, cuisine_id: query.cuisine_id }
  })
  if (Array.isArray(data)) {
    return { total: data.length, items: data as Tasting[] }
  }
  const obj = (data ?? {}) as Partial<TastingListResponse>
  const items = Array.isArray(obj.items) ? obj.items : []
  return { total: typeof obj.total === 'number' ? obj.total : items.length, items }
}

/** PUT /api/tastings/{tasting_id} */
export function updateTasting(tastingId: string, payload: TastingPayload) {
  return put<Tasting>(`/tastings/${encodeURIComponent(tastingId)}`, payload)
}

/** DELETE /api/tastings/{tasting_id} */
export function deleteTasting(tastingId: string) {
  return del<unknown>(`/tastings/${encodeURIComponent(tastingId)}`)
}