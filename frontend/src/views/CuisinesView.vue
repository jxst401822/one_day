<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useCuisinesStore } from '@/stores/cuisines'
import type { Cuisine } from '@/types'
import CuisineCard from '@/components/CuisineCard.vue'
import StateBlock from '@/components/StateBlock.vue'

const store = useCuisinesStore()

const EIGHT_ORDER = ['鲁菜', '川菜', '粤菜', '苏菜', '闽菜', '浙菜', '湘菜', '徽菜']

const eightMajor = computed(() => {
  const list = store.list.filter((c) => c.tags?.includes('八大菜系'))
  return [...list].sort(
    (a, b) => EIGHT_ORDER.indexOf(a.name_zh) - EIGHT_ORDER.indexOf(b.name_zh)
  )
})

const countryGroups = computed(() => {
  const groups = new Map<string, Cuisine[]>()
  for (const c of store.list) {
    if (c.tags?.includes('八大菜系')) continue
    const key = c.country || '其他'
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key)!.push(c)
  }
  // 中国在前，其余按菜系数量降序
  return [...groups.entries()].sort((a, b) => {
    if (a[0] === '中国') return -1
    if (b[0] === '中国') return 1
    return b[1].length - a[1].length || a[0].localeCompare(b[0], 'zh')
  })
})

const tastedCount = computed(() => store.list.filter((c) => c.tasted).length)

onMounted(() => store.ensureLoaded())
</script>

<template>
  <div class="page cuisines-page">
    <header class="page-head rise">
      <div>
        <p class="kicker">CUISINES OF THE WORLD</p>
        <h1>菜系版图</h1>
        <p class="sub">
          八大菜系是这本护照的首页签证；其余国度，等你一道道菜去解锁。
          <template v-if="store.loaded">
            已打卡 <b>{{ tastedCount }}</b> / {{ store.list.length }} 个菜系。
          </template>
        </p>
      </div>
      <span class="head-stamp stamp" aria-hidden="true">系</span>
    </header>

    <StateBlock
      :loading="store.loading && !store.loaded"
      :error="store.error"
      :empty="store.loaded && store.list.length === 0"
      empty-title="菜系库还空着"
      empty-hint="后端导入 cuisines_seed.json 后，这里会铺开整张味觉地图。"
      seal-char="系"
      :skeleton-rows="8"
      @retry="store.ensureLoaded(true)"
    >
      <!-- 八大菜系 -->
      <section v-if="eightMajor.length" class="eight-section">
        <div class="section-head">
          <span class="seal-square">八</span>
          <h2>八大菜系</h2>
          <span class="en">EIGHT MAJOR CUISINES</span>
        </div>
        <div class="eight-grid stagger">
          <CuisineCard v-for="c in eightMajor" :key="c.cuisine_id" :cuisine="c" />
        </div>
      </section>

      <!-- 按国家分组 -->
      <section v-for="[country, list] in countryGroups" :key="country" class="country-section">
        <div class="section-head">
          <span class="seal-square">{{ country.charAt(0) }}</span>
          <h2>{{ country }}</h2>
          <span class="en">{{ list.length }} CUISINES</span>
        </div>
        <div class="country-grid">
          <CuisineCard v-for="c in list" :key="c.cuisine_id" :cuisine="c" />
        </div>
      </section>
    </StateBlock>
  </div>
</template>

<style scoped>
.page-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
}
.kicker {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.36em;
  color: var(--saffron-deep);
  font-weight: 700;
}
.page-head h1 {
  margin: 0;
  font-size: 36px;
  font-weight: 900;
}
.sub {
  margin: 10px 0 0;
  font-size: 13.5px;
  color: var(--ink-soft);
  line-height: 1.8;
  max-width: 640px;
}
.sub b {
  color: var(--chili);
}
.head-stamp {
  width: 84px;
  height: 84px;
  font-size: 36px;
  transform: rotate(9deg);
  opacity: 0.75;
  flex: none;
  margin-top: 8px;
}
.eight-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}
.country-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.country-section {
  margin-top: 8px;
}
</style>