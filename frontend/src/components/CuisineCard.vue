<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import type { Cuisine } from '@/types'
import { firstChar, sealColor } from '@/utils/format'

const props = defineProps<{ cuisine: Cuisine }>()
const router = useRouter()

const available = computed(() => props.cuisine.dish_count > 0)
const color = computed(() =>
  props.cuisine.tasted ? sealColor(props.cuisine.cuisine_id) : 'var(--ink-faint)'
)
const rotation = computed(() => {
  let h = 0
  for (const ch of props.cuisine.cuisine_id) h = (h * 31 + ch.charCodeAt(0)) | 0
  return ((Math.abs(h) % 9) - 4) * 1.2
})

function open() {
  if (available.value) router.push(`/cuisines/${props.cuisine.cuisine_id}`)
}
</script>

<template>
  <article
    class="cuisine-card paper-card"
    :class="{ lift: available, tasted: cuisine.tasted, disabled: !available }"
    :tabindex="available ? 0 : -1"
    @click="open"
    @keyup.enter="open"
  >
    <div class="seal-wrap">
      <span
        class="stamp seal"
        :style="{ color, transform: `rotate(${rotation}deg)` }"
      >
        {{ firstChar(cuisine.name_zh) }}
      </span>
      <span v-if="cuisine.tasted" class="visited-tag stamp-tag" :style="{ color }">已打卡</span>
    </div>

    <div class="info">
      <h3 class="name serif">{{ cuisine.name_zh }}</h3>
      <p class="en">{{ cuisine.name_en }}</p>
      <p class="region">{{ cuisine.country }}<template v-if="cuisine.region"> · {{ cuisine.region }}</template></p>
      <div v-if="cuisine.flavor_tags?.length" class="flavors">
        <span v-for="f in cuisine.flavor_tags.slice(0, 4)" :key="f">{{ f }}</span>
      </div>
    </div>

    <div class="count" :class="{ zero: !available }">
      <template v-if="available">
        <b>{{ cuisine.dish_count }}</b>
        <i>道菜</i>
      </template>
      <template v-else>
        <b class="pending">待收录</b>
      </template>
    </div>
  </article>
</template>

<style scoped>
.cuisine-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 18px 18px;
  cursor: pointer;
  overflow: hidden;
  outline: none;
}
.cuisine-card.disabled {
  cursor: not-allowed;
  opacity: 0.62;
  background: var(--paper-overlay);
  border-style: dashed;
}
.cuisine-card:focus-visible {
  border-color: var(--chili);
  box-shadow: 0 0 0 3px rgba(199, 62, 29, 0.25);
}
.cuisine-card.tasted {
  border-color: var(--line-strong);
  background:
    radial-gradient(240px 120px at 100% 0%, rgba(233, 161, 59, 0.14), transparent 70%),
    var(--paper-card);
}
.cuisine-card.tasted::before {
  content: '';
  position: absolute;
  inset: 4px;
  border: 1px dashed rgba(199, 62, 29, 0.28);
  border-radius: 7px;
  pointer-events: none;
}
.seal-wrap {
  position: relative;
  flex: none;
}
.seal {
  width: 64px;
  height: 64px;
  font-size: 28px;
  transition: transform 0.35s cubic-bezier(0.22, 1.4, 0.36, 1);
}
.cuisine-card:hover .seal {
  transform: rotate(0deg) scale(1.06) !important;
}
.visited-tag {
  position: absolute;
  bottom: -8px;
  left: 50%;
  transform: translateX(-50%) rotate(-4deg);
  background: var(--paper-card);
  font-size: 10px;
  padding: 1px 6px;
  white-space: nowrap;
}
.info {
  flex: 1;
  min-width: 0;
}
.name {
  margin: 0;
  font-size: 19px;
  font-weight: 700;
}
.en {
  margin: 2px 0 0;
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--ink-faint);
  text-transform: uppercase;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.region {
  margin: 5px 0 0;
  font-size: 12px;
  color: var(--ink-soft);
}
.flavors {
  margin-top: 7px;
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}
.flavors span {
  font-size: 10.5px;
  padding: 1px 7px;
  border-radius: 999px;
  color: var(--jade);
  background: var(--jade-soft);
  border: 1px solid rgba(46, 125, 91, 0.25);
}
.count {
  flex: none;
  text-align: center;
  color: var(--ink-soft);
  padding-left: 10px;
  border-left: 1px dashed var(--line-strong);
}
.count b {
  display: block;
  font-size: 22px;
  font-family: var(--font-serif);
  color: var(--chili);
}
.count i {
  font-style: normal;
  font-size: 11px;
  color: var(--ink-faint);
}
.count.zero {
  border-left-style: dashed;
}
.count .pending {
  font-size: 13px;
  color: var(--ink-faint);
  writing-mode: horizontal-tb;
  letter-spacing: 0.15em;
}
</style>