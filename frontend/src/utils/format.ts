/** 主题色系与通用小工具 */

/** 图表 / 印章共用的主题色板（6–8 色，亮度与色相均可区分） */
export const THEME_CHART_COLORS = [
  '#c73e1d', // 辣椒红
  '#e9a13b', // 藏红花黄
  '#2e7d5b', // 翡翠绿
  '#3a5ba0', // 靛蓝
  '#b03a8f', // 品红
  '#8a6d3b', // 茶褐
  '#5b8c85', // 青瓷
  '#d96c4f' // 陶土橙
]

/** 占位图渐变对（同一菜系/国家哈希到同一组，稳定不闪变） */
const PLACEHOLDER_GRADIENTS: [string, string][] = [
  ['#c73e1d', '#e9a13b'],
  ['#2e7d5b', '#8fb996'],
  ['#3a5ba0', '#7d97cf'],
  ['#b03a8f', '#e9a13b'],
  ['#8a6d3b', '#d9b98a'],
  ['#5b8c85', '#a8c8c0'],
  ['#d96c4f', '#f0c987'],
  ['#9e2f14', '#c73e1d']
]

export function hashString(s: string): number {
  let h = 0
  for (let i = 0; i < s.length; i++) {
    h = (h * 31 + s.charCodeAt(i)) | 0
  }
  return Math.abs(h)
}

export function placeholderGradient(seed: string): [string, string] {
  return PLACEHOLDER_GRADIENTS[hashString(seed || 'dish') % PLACEHOLDER_GRADIENTS.length]
}

export function sealColor(seed: string): string {
  return THEME_CHART_COLORS[hashString(seed || 'cuisine') % THEME_CHART_COLORS.length]
}

/** 今天的 YYYY-MM-DD（本地时区） */
export function todayStr(): string {
  const d = new Date()
  const m = `${d.getMonth() + 1}`.padStart(2, '0')
  const day = `${d.getDate()}`.padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

/** 2026-10-05 → 2026年10月5日 */
export function formatDateZh(iso: string): string {
  if (!iso) return ''
  const [y, m, d] = iso.slice(0, 10).split('-')
  if (!y || !m || !d) return iso
  return `${y}年${Number(m)}月${Number(d)}日`
}

/** 2026-10 → 10月（跨年时带年份） */
export function formatMonthZh(month: string, withYear = false): string {
  const [y, m] = month.split('-')
  if (!y || !m) return month
  return withYear ? `${y}年${Number(m)}月` : `${Number(m)}月`
}

/** 菜名首字（占位图 / 印章用） */
export function firstChar(name: string): string {
  return (name || '菜').trim().charAt(0)
}

export function difficultyText(d: number | null | undefined): string {
  if (d == null) return '难度未知'
  return '★'.repeat(Math.max(0, Math.min(5, d))) + '☆'.repeat(Math.max(0, 5 - Math.min(5, d)))
}