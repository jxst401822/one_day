import { defineStore } from 'pinia'
import { createTasting, deleteTasting, fetchTastings, updateTasting } from '@/api/tastings'
import { usePassportStore } from './passport'
import type { Tasting, TastingPayload, TastingQuery } from '@/types'

/** 打卡列表管理；所有写操作成功后刷新护照统计，保证首页/护照页同步 */
export const useTastingsStore = defineStore('tastings', {
  state: () => ({
    items: [] as Tasting[],
    total: 0,
    page: 1,
    size: 50,
    loading: false,
    loaded: false,
    error: null as string | null
  }),
  actions: {
    async fetchList(query: TastingQuery = {}) {
      this.loading = true
      this.error = null
      try {
        const res = await fetchTastings({ page: query.page ?? 1, size: query.size ?? 50, ...query })
        this.items = res.items
        this.total = res.total
        this.page = query.page ?? 1
        this.size = query.size ?? 50
        this.loaded = true
      } catch (e) {
        this.error = (e as Error).message ?? '打卡记录加载失败'
      } finally {
        this.loading = false
      }
    },
    async create(payload: TastingPayload): Promise<Tasting> {
      const created = await createTasting(payload)
      await this.afterMutation()
      return created
    },
    async update(tastingId: string, payload: TastingPayload): Promise<Tasting> {
      const updated = await updateTasting(tastingId, payload)
      await this.afterMutation()
      return updated
    },
    async remove(tastingId: string): Promise<void> {
      await deleteTasting(tastingId)
      await this.afterMutation()
    },
    async afterMutation() {
      const passport = usePassportStore()
      await Promise.all([
        passport.refresh(),
        this.loaded ? this.fetchList({ page: this.page, size: this.size }) : Promise.resolve()
      ])
    }
  }
})