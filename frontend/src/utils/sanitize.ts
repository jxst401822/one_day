/**
 * 搜索高亮安全渲染：后端 highlight 片段只允许 <em>/</em> 标签。
 * 做法：先整体 HTML 转义，再把转义后的 em 标签还原，
 * 保证 v-html 的内容中不可能出现 em 以外的任何标签。
 */
export function sanitizeHighlight(raw: string): string {
  const escaped = String(raw)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
  return escaped.replace(/&lt;em&gt;/g, '<em>').replace(/&lt;\/em&gt;/g, '</em>')
}

/** 取 highlight 中某个字段的第一条片段（已 sanitize），无则返回 null */
export function highlightFragment(
  highlight: Record<string, string[]> | undefined | null,
  field: string
): string | null {
  const arr = highlight?.[field]
  if (!arr || arr.length === 0 || !arr[0]) return null
  return sanitizeHighlight(arr[0])
}