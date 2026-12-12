import { post } from './client'
import type { AskResponse } from '@/types'

/**
 * POST /api/ask {question}
 * silent=true：llm_unavailable 等错误由 AskView 在对话内优雅展示
 */
export function askQuestion(question: string) {
  return post<AskResponse>('/ask', { question }, { silent: true, timeout: 120000 })
}