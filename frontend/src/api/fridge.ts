import { post } from './client'
import type { FridgeRequest, FridgeResponse } from '@/types'

/** POST /api/fridge */
export function fridgeCook(body: FridgeRequest) {
  return post<FridgeResponse>('/fridge', body)
}