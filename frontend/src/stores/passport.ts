import { defineStore } from 'pinia'
import { fetchPassportStats } from '@/api/passport'
import type { PassportStats } from '@/types'
import type { ApiError } from '@/api/client'

/**
 * 护照统计缓存：首页摘要与护照页共享。
 * 打卡成功后由 tastings store 调用 refresh() 同步。
 */
export const usePassportStore = defineStore('passport', {
  state: () => ({
    stats: null as PassportStats | null,
    loading: false,
    error: null as string | null,
    loaded: false
  }),
  getters: {
    eightUnlockedCount: (s) => s.stats?.eight_major.unlocked.length ?? 0
  },
  actions: {
    async refresh() {
      this.loading = true
      this.error = null
      try {
        this.stats = await fetchPassportStats()
        this.loaded = true
      } catch (e) {
        this.error = (e as ApiError).message ?? '护照统计加载失败'
      } finally {
        this.loading = false
      }
    },
    async ensureLoaded() {
      if (!this.loaded && !this.loading) await this.refresh()
    }
  }
})