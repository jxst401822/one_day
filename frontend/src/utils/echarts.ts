/**
 * ECharts 统一入口：完整引入（黑客松体积不敏感），
 * vue-echarts 与本文件共享同一个 echarts/core 实例。
 */
import * as echarts from 'echarts'

export default echarts
export type { EChartsOption } from 'echarts'

let worldMapPromise: Promise<void> | null = null

/** 运行时 fetch public/geo/world.json 并注册 'world' 地图（全局仅一次） */
export function ensureWorldMap(): Promise<void> {
  if (!worldMapPromise) {
    worldMapPromise = fetch('/geo/world.json')
      .then((res) => {
        if (!res.ok) throw new Error(`世界地图加载失败（HTTP ${res.status}）`)
        return res.json()
      })
      .then((geoJson) => {
        echarts.registerMap('world', geoJson as Parameters<typeof echarts.registerMap>[1])
      })
      .catch((err) => {
        worldMapPromise = null
        throw err
      })
  }
  return worldMapPromise
}