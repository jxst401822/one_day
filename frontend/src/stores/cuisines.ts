import { defineStore } from 'pinia'
import { fetchCuisines } from '@/api/cuisines'
import type { Cuisine } from '@/types'

/** 菜系列表缓存：菜系页 / 打卡表单下拉 / 搜索分面 name→id 映射共用 */
export const useCuisinesStore = defineStore('cuisines', {
  state: () => ({
    list: [] as Cuisine[],
    loading: false,
    loaded: false,
    error: null as string | null
  }),
  getters: {
    byId: (s) => {
      const map = new Map<string, Cuisine>()
      for (const c of s.list) map.set(c.cuisine_id, c)
      return map
    },
    idByName: (s) => {
      const map = new Map<string, string>()
      for (const c of s.list) map.set(c.name_zh, c.cuisine_id)
      return map
    },
    eightMajor: (s) => s.list.filter((c) => c.tags?.includes('八大菜系'))
  },
  actions: {
    async ensureLoaded(force = false) {
      if (this.loaded && !force) return
      if (this.loading) return
      this.loading = true
      this.error = null
      try {
        this.list = await fetchCuisines()
        this.loaded = true
      } catch (e) {
        this.error = (e as Error).message ?? '菜系列表加载失败'
      } finally {
        this.loading = false
      }
    }
  }
})