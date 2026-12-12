<script setup lang="ts">
import type { SearchExplain } from '@/types'

defineProps<{ explain: SearchExplain }>()

function rank(v: number | null): string {
  return v == null ? '—' : `#${v}`
}
</script>

<template>
  <div class="explain-badge" title="关键词排名 / 向量排名 / RRF 融合得分">
    <span class="chip bm25">
      <i>BM25</i>
      <b>{{ rank(explain.bm25_rank) }}</b>
    </span>
    <span class="chip knn">
      <i>KNN</i>
      <b>{{ rank(explain.knn_rank) }}</b>
    </span>
    <span class="chip rrf">
      <i>RRF</i>
      <b>{{ explain.rrf_score.toFixed(4) }}</b>
    </span>
  </div>
</template>

<style scoped>
.explain-badge {
  display: inline-flex;
  gap: 6px;
  flex-wrap: wrap;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 8px;
  border-radius: 5px;
  font-size: 11px;
  border: 1px solid;
  font-variant-numeric: tabular-nums;
}
.chip i {
  font-style: normal;
  font-weight: 700;
  letter-spacing: 0.06em;
  opacity: 0.75;
  font-size: 10px;
}
.chip b {
  font-weight: 700;
}
.bm25 {
  color: var(--indigo);
  border-color: rgba(58, 91, 160, 0.4);
  background: var(--indigo-soft);
}
.knn {
  color: var(--jade);
  border-color: rgba(46, 125, 91, 0.4);
  background: var(--jade-soft);
}
.rrf {
  color: var(--chili);
  border-color: rgba(199, 62, 29, 0.4);
  background: var(--chili-soft);
}
</style>