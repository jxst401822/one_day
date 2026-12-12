<script setup lang="ts">
import { computed } from 'vue'
import type { EightMajorProgress } from '@/types'
import { THEME_CHART_COLORS } from '@/utils/format'

const props = defineProps<{ progress: EightMajorProgress }>()

const ORDER = ['鲁菜', '川菜', '粤菜', '苏菜', '闽菜', '浙菜', '湘菜', '徽菜']

const badges = computed(() =>
  ORDER.map((name, i) => {
    const unlocked = props.progress.unlocked.includes(name)
    return {
      name,
      char: name.charAt(0),
      unlocked,
      color: unlocked ? THEME_CHART_COLORS[i % THEME_CHART_COLORS.length] : '#b3a68f',
      rotation: ((i * 7) % 9) - 4,
      delay: i * 0.07
    }
  })
)
</script>

<template>
  <div class="badges">
    <div
      v-for="b in badges"
      :key="b.name"
      class="badge"
      :class="{ unlocked: b.unlocked, locked: !b.unlocked }"
      :style="{ '--seal-color': b.color, '--rot': `${b.rotation}deg`, animationDelay: `${b.delay}s` }"
    >
      <span class="seal-circle stamp" :class="{ 'stamp-slam': b.unlocked }">
        <span class="char serif">{{ b.char }}</span>
      </span>
      <b class="name serif">{{ b.name }}</b>
      <i class="status">{{ b.unlocked ? '已解锁' : '待解锁' }}</i>
    </div>
  </div>
</template>

<style scoped>
.badges {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  gap: 14px;
}
.badge {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px 6px 13px;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: var(--paper-card);
  animation: rise-in 0.6s cubic-bezier(0.22, 1, 0.36, 1) both;
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}
.badge:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-card);
}
.badge.locked {
  background: transparent;
  border-style: dashed;
  border-color: var(--line-strong);
}
.seal-circle {
  width: 62px;
  height: 62px;
  color: var(--seal-color);
  transform: rotate(var(--rot));
}
.badge.locked .seal-circle {
  color: #b7a98f;
  border-style: dashed;
  box-shadow: none;
  opacity: 0.65;
  background: none;
}
.badge.locked .seal-circle::after {
  border-style: dotted;
  opacity: 0.4;
}
.char {
  font-size: 27px;
}
.name {
  font-size: 14px;
  color: var(--ink);
}
.badge.locked .name {
  color: var(--ink-faint);
}
.status {
  font-style: normal;
  font-size: 10.5px;
  letter-spacing: 0.16em;
  color: var(--seal-color);
  border: 1px solid currentColor;
  border-radius: 999px;
  padding: 1px 8px;
}
.badge.locked .status {
  color: var(--ink-faint);
  border-style: dashed;
}
</style>