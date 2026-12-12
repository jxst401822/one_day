<script setup lang="ts">
withDefaults(
  defineProps<{
    loading?: boolean
    error?: string | null
    empty?: boolean
    emptyTitle?: string
    emptyHint?: string
    sealChar?: string
    skeletonRows?: number
  }>(),
  {
    loading: false,
    error: null,
    empty: false,
    emptyTitle: '这里还空着',
    emptyHint: '',
    sealChar: '空',
    skeletonRows: 5
  }
)

defineEmits<{ (e: 'retry'): void }>()
</script>

<template>
  <div v-if="loading" class="loading-wrap">
    <el-skeleton :rows="skeletonRows" animated />
  </div>
  <div v-else-if="error" class="state-block paper-card">
    <div class="stamp state-seal err">!</div>
    <h3>加载失败了</h3>
    <p>{{ error }}</p>
    <el-button type="primary" plain @click="$emit('retry')">重试</el-button>
  </div>
  <div v-else-if="empty" class="state-block paper-card">
    <div class="stamp state-seal">{{ sealChar }}</div>
    <h3>{{ emptyTitle }}</h3>
    <p v-if="emptyHint">{{ emptyHint }}</p>
    <slot name="empty-action" />
  </div>
  <slot v-else />
</template>

<style scoped>
.loading-wrap {
  padding: 26px;
  background: var(--paper-card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
}
.state-block.err .state-seal,
.state-seal.err {
  color: var(--danger);
}
</style>