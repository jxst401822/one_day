import axios, { AxiosError, type AxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'

/** 后端统一错误结构 {"error": {"code": "...", "message": "..."}} */
export interface ApiErrorBody {
  error: { code: string; message: string }
}

export class ApiError extends Error {
  code: string
  status: number | null
  constructor(code: string, message: string, status: number | null) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

declare module 'axios' {
  export interface AxiosRequestConfig {
    /** 为 true 时拦截器不弹 ElMessage，由调用方自行处理错误 */
    silent?: boolean
  }
}

export const http = axios.create({
  baseURL: '/api',
  timeout: 30000
})

http.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    let apiError: ApiError
    const body = error.response?.data
    if (body && typeof body === 'object' && body.error && typeof body.error.message === 'string') {
      apiError = new ApiError(body.error.code ?? 'unknown', body.error.message, error.response?.status ?? null)
    } else if (error.response) {
      apiError = new ApiError(
        'http_error',
        `服务返回异常（HTTP ${error.response.status}），请稍后重试`,
        error.response.status
      )
    } else if (error.code === 'ECONNABORTED') {
      apiError = new ApiError('timeout', '请求超时了，后端可能正在忙，请稍后重试', null)
    } else {
      apiError = new ApiError(
        'network_error',
        '无法连接后端服务，请确认 FastAPI 已在 http://localhost:8000 启动',
        null
      )
    }
    if (!error.config?.silent) {
      ElMessage.error(apiError.message)
    }
    return Promise.reject(apiError)
  }
)

/** 兼容后端返回裸数组或 { items: [...] } 两种列表形态 */
export function asList<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[]
  if (data && typeof data === 'object' && Array.isArray((data as { items?: unknown }).items)) {
    return (data as { items: T[] }).items
  }
  return []
}

export async function get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  const res = await http.get<T>(url, config)
  return res.data
}

export async function post<T>(url: string, body?: unknown, config?: AxiosRequestConfig): Promise<T> {
  const res = await http.post<T>(url, body, config)
  return res.data
}

export async function put<T>(url: string, body?: unknown, config?: AxiosRequestConfig): Promise<T> {
  const res = await http.put<T>(url, body, config)
  return res.data
}

export async function del<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  const res = await http.delete<T>(url, config)
  return res.data
}