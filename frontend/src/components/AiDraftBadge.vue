<script setup lang="ts">
withDefaults(defineProps<{ size?: 'small' | 'normal' }>(), { size: 'normal' })
</script>

<template>
  <el-tooltip content="该内容由 AI 生成初稿，尚未经人工核对" placement="top">
    <span class="ai-badge" :class="size">
      <svg viewBox="0 0 16 16" width="11" height="11" aria-hidden="true">
        <path
          fill="currentColor"
          d="M8 0l1.8 4.9L14.7 6.7l-4.9 1.8L8 13.4 6.2 8.5 1.3 6.7l4.9-1.8L8 0zm5 10l.9 2.3 2.3.9-2.3.9-.9 2.3-.9-2.3-2.3-.9 2.3-.9.9-2.3z"
        />
      </svg>
      AI 生成，待核对
    </span>
  </el-tooltip>
</template>

<style scoped>
.ai-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: var(--magenta);
  background: linear-gradient(120deg, var(--ai-soft), #ece0f6);
  border: 1px solid rgba(176, 58, 143, 0.35);
  white-space: nowrap;
  cursor: help;
}
.ai-badge.small {
  font-size: 10px;
  padding: 1px 6px;
}
</style>