/** 与后端 §6.9 / §6.1 对应的问答与健康检查类型（snake_case，不做转换） */

export interface AskRequest {
  question: string
}

export interface AskSource {
  type: 'dish' | 'cuisine'
  id: string
  title: string
}

export interface AskResponse {
  answer: string
  sources: AskSource[]
}

export interface HealthResponse {
  es: string
  es_version: string
  indices: Record<string, number>
  embedding: string
}