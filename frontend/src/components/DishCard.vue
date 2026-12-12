<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import type { DishSummary, SearchExplain } from '@/types'
import { highlightFragment } from '@/utils/sanitize'
import { difficultyText } from '@/utils/format'
import DishImage from './DishImage.vue'
import ExplainBadge from './ExplainBadge.vue'

const props = defineProps<{
  dish: DishSummary
  highlight?: Record<string, string[]> | null
  explain?: SearchExplain | null
  reason?: string | null
  strategy?: string | null
  /** 冰箱模式：已有 / 缺少食材与覆盖率 */
  matched?: string[] | null
  missing?: string[] | null
  coverage?: number | null
}>()

const router = useRouter()

const nameHtml = computed(() => highlightFragment(props.highlight, 'name_zh'))
const descHtml = computed(() => highlightFragment(props.highlight, 'description_zh'))
const coveragePct = computed(() =>
  props.coverage == null ? null : Math.round(props.coverage * 100)
)
const strategyLabel = computed(() =>
  props.strategy === 'cold_start' ? '冷启动推荐' : props.strategy === 'profile' ? '口味画像' : null
)

function open() {
  router.push(`/dishes/${props.dish.dish_id}`)
}
</script>

<template>
  <article class="dish-card paper-card lift" tabindex="0" @click="open" @keyup.enter="open">
    <div class="cover">
      <DishImage :src="dish.image_url" :name="dish.name_zh" :seed="dish.cuisine_name || dish.country" rounded="0" />
      <span v-if="dish.tasted" class="tasted-stamp stamp">已尝</span>
      <span v-if="coveragePct != null" class="coverage-pill" :class="{ full: coveragePct === 100 }">
        覆盖 {{ coveragePct }}%
      </span>
      <span v-if="dish.country" class="country-chip">{{ dish.country }}</span>
    </div>

    <div class="body">
      <h3 class="name serif">
        <span v-if="nameHtml" class="hl" v-html="nameHtml"></span>
        <template v-else>{{ dish.name_zh }}</template>
      </h3>
      <p class="meta">
        <span class="cuisine">{{ dish.cuisine_name }}</span>
        <span v-if="dish.difficulty != null" class="difficulty" :title="`难度 ${dish.difficulty}/5`">
          {{ difficultyText(dish.difficulty) }}
        </span>
      </p>

      <p v-if="descHtml" class="desc hl" v-html="descHtml"></p>
      <p v-else-if="dish.description_zh" class="desc">{{ dish.description_zh }}</p>

      <div v-if="dish.flavor_tags?.length" class="flavors">
        <span v-for="f in dish.flavor_tags.slice(0, 4)" :key="f" class="flavor">{{ f }}</span>
      </div>

      <div v-if="matched || missing" class="fridge-rows">
        <div v-if="matched?.length" class="fridge-row">
          <span class="fridge-label have">已有</span>
          <span v-for="m in matched" :key="m" class="ing have">{{ m }}</span>
        </div>
        <div v-if="missing?.length" class="fridge-row">
          <span class="fridge-label lack">缺少</span>
          <span v-for="m in missing" :key="m" class="ing lack">{{ m }}</span>
        </div>
        <div v-if="missing && missing.length === 0" class="all-set">食材齐了，开火吧！</div>
        <el-progress
          v-if="coveragePct != null"
          :percentage="coveragePct"
          :stroke-width="7"
          :show-text="false"
          class="coverage-bar"
        />
      </div>

      <p v-if="reason" class="reason">
        <span class="reason-mark">荐</span>
        {{ reason }}
      </p>

      <div class="foot">
        <ExplainBadge v-if="explain" :explain="explain" />
        <span v-if="strategyLabel" class="strategy">{{ strategyLabel }}</span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.dish-card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  cursor: pointer;
  outline: none;
}
.dish-card:focus-visible {
  border-color: var(--chili);
  box-shadow: 0 0 0 3px rgba(199, 62, 29, 0.25);
}
.cover {
  position: relative;
  height: 158px;
  flex: none;
  overflow: hidden;
}
.dish-card:hover .cover :deep(img) {
  transform: scale(1.07);
}
.country-chip {
  position: absolute;
  left: 10px;
  bottom: 10px;
  padding: 2px 9px;
  font-size: 11px;
  letter-spacing: 0.08em;
  color: #fdf6e8;
  background: rgba(42, 33, 28, 0.62);
  backdrop-filter: blur(3px);
  border-radius: 999px;
}
.tasted-stamp {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 46px;
  height: 46px;
  font-size: 14px;
  color: #fdf3e3;
  background: rgba(199, 62, 29, 0.88);
  border-color: rgba(253, 243, 227, 0.9);
  box-shadow: inset 0 0 0 2px rgba(199, 62, 29, 0.9), inset 0 0 0 3px rgba(253, 243, 227, 0.85);
  transform: rotate(-12deg);
  letter-spacing: 0.1em;
}
.tasted-stamp::after {
  border-color: rgba(253, 243, 227, 0.75);
}
.coverage-pill {
  position: absolute;
  top: 10px;
  left: 10px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  color: #fff8ec;
  background: var(--saffron-deep);
  box-shadow: 0 2px 8px rgba(42, 33, 28, 0.3);
}
.coverage-pill.full {
  background: var(--jade);
}
.body {
  padding: 13px 15px 14px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  flex: 1;
}
.name {
  margin: 0;
  font-size: 17px;
  line-height: 1.35;
  font-weight: 700;
}
.meta {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: var(--ink-soft);
}
.cuisine {
  color: var(--indigo);
  font-weight: 600;
}
.difficulty {
  color: var(--saffron-deep);
  letter-spacing: 1px;
  font-size: 11px;
}
.desc {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.65;
  color: var(--ink-soft);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.flavors {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
.flavor {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 999px;
  color: var(--chili);
  background: var(--chili-soft);
  border: 1px solid rgba(199, 62, 29, 0.25);
}
.fridge-rows {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.fridge-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
}
.fridge-label {
  font-size: 11px;
  font-weight: 700;
  flex: none;
}
.fridge-label.have { color: var(--jade); }
.fridge-label.lack { color: var(--saffron-deep); }
.ing {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 4px;
  border: 1px solid;
}
.ing.have {
  color: var(--jade);
  background: var(--jade-soft);
  border-color: rgba(46, 125, 91, 0.35);
}
.ing.lack {
  color: var(--saffron-deep);
  background: var(--saffron-soft);
  border-color: rgba(192, 127, 29, 0.4);
}
.all-set {
  font-size: 12px;
  color: var(--jade);
  font-weight: 700;
}
.coverage-bar {
  margin-top: 2px;
}
.reason {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-soft);
  background: var(--saffron-soft);
  border-left: 3px solid var(--saffron);
  padding: 6px 9px;
  border-radius: 0 6px 6px 0;
}
.reason-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 17px;
  height: 17px;
  margin-right: 5px;
  border-radius: 4px;
  background: var(--chili);
  color: #fdf3e3;
  font-size: 10px;
  font-family: var(--font-serif);
  transform: rotate(-4deg);
  vertical-align: -3px;
}
.foot {
  margin-top: auto;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.strategy {
  font-size: 10.5px;
  letter-spacing: 0.1em;
  color: var(--purple);
  border: 1px dashed rgba(124, 77, 188, 0.5);
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--ai-soft);
}
</style>