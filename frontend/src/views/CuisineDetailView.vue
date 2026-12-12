<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { fetchCuisineDetail } from '@/api/cuisines'
import type { CuisineDetail } from '@/types'
import { firstChar, sealColor } from '@/utils/format'
import DishCard from '@/components/DishCard.vue'
import AiDraftBadge from '@/components/AiDraftBadge.vue'
import StateBlock from '@/components/StateBlock.vue'

const route = useRoute()

const detail = ref<CuisineDetail | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

async function load() {
  const id = String(route.params.id ?? '')
  if (!id) return
  loading.value = true
  error.value = null
  detail.value = null
  try {
    detail.value = await fetchCuisineDetail(id)
  } catch (e) {
    error.value = (e as Error).message ?? '菜系详情加载失败'
  } finally {
    loading.value = false
  }
}

watch(() => route.params.id, load, { immediate: true })
</script>

<template>
  <div class="page cuisine-detail">
    <StateBlock
      :loading="loading"
      :error="error"
      :empty="!loading && !error && !detail"
      empty-title="没有找到这个菜系"
      seal-char="系"
      :skeleton-rows="8"
      @retry="load"
    >
      <template v-if="detail">
        <header class="hero paper-card rise">
          <div class="hero-seal">
            <span
              class="stamp big-seal"
              :style="{ color: detail.tasted ? sealColor(detail.cuisine_id) : 'var(--chili)' }"
            >
              {{ firstChar(detail.name_zh) }}
            </span>
            <span v-if="detail.tasted" class="stamp-tag tasted-tag">已打卡</span>
          </div>
          <div class="hero-info">
            <p class="crumb">
              <router-link to="/cuisines">菜系版图</router-link>
              <span> / {{ detail.country }}</span>
            </p>
            <h1 class="serif">
              {{ detail.name_zh }}
              <small>{{ detail.name_en }}</small>
            </h1>
            <p class="region">
              {{ detail.country }}<template v-if="detail.region"> · {{ detail.region }}</template>
              <template v-if="detail.dish_count != null"> · 库内 {{ detail.dish_count }} 道菜</template>
            </p>
            <div class="tags">
              <span v-for="t in detail.tags ?? []" :key="t" class="tag major">{{ t }}</span>
              <span v-for="f in detail.flavor_tags ?? []" :key="f" class="tag flavor">{{ f }}</span>
            </div>
          </div>
        </header>

        <section class="origin paper-card rise" style="animation-delay: 0.1s">
          <div class="section-head inline">
            <span class="seal-square">源</span>
            <h2>由来</h2>
            <span class="en">ORIGIN STORY</span>
            <AiDraftBadge v-if="!detail.verified" />
          </div>
          <p class="story">{{ detail.origin_story || '这个菜系的故事还没有写下来。' }}</p>
          <div v-if="detail.signature_dishes?.length" class="signature">
            <span class="sig-label">代表菜：</span>
            <span v-for="d in detail.signature_dishes" :key="d" class="sig-chip">{{ d }}</span>
          </div>
        </section>

        <section class="dishes-section">
          <div class="section-head">
            <span class="seal-square">菜</span>
            <h2>代表菜</h2>
            <span class="en">SIGNATURE DISHES</span>
          </div>
          <StateBlock
            :empty="!detail.dishes || detail.dishes.length === 0"
            empty-title="这个菜系还没有收录菜品"
            empty-hint="等数据导入后，这里会摆上它的代表菜。"
            seal-char="菜"
          >
            <div class="dish-grid stagger">
              <DishCard
                v-for="d in (detail.dishes ?? []).slice(0, 12)"
                :key="d.dish_id"
                :dish="d"
              />
            </div>
          </StateBlock>
        </section>
      </template>
    </StateBlock>
  </div>
</template>

<style scoped>
.hero {
  display: flex;
  gap: 28px;
  align-items: center;
  padding: 30px 34px;
  background:
    radial-gradient(420px 220px at 100% 0%, rgba(233, 161, 59, 0.14), transparent 65%),
    var(--paper-card);
}
.hero-seal {
  position: relative;
  flex: none;
}
.big-seal {
  width: 110px;
  height: 110px;
  font-size: 48px;
  transform: rotate(-8deg);
}
.tasted-tag {
  position: absolute;
  bottom: -10px;
  left: 50%;
  transform: translateX(-50%) rotate(-4deg);
  background: var(--paper-card);
  white-space: nowrap;
}
.crumb {
  margin: 0 0 6px;
  font-size: 12px;
  color: var(--ink-faint);
}
.hero-info h1 {
  margin: 0;
  font-size: 34px;
  font-weight: 900;
}
.hero-info h1 small {
  font-size: 14px;
  font-weight: 400;
  color: var(--ink-faint);
  letter-spacing: 0.1em;
  margin-left: 12px;
  text-transform: uppercase;
  font-family: var(--font-body);
}
.region {
  margin: 8px 0 0;
  font-size: 13px;
  color: var(--ink-soft);
}
.tags {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}
.tag {
  font-size: 12px;
  padding: 3px 12px;
  border-radius: 999px;
  border: 1px solid;
}
.tag.major {
  color: var(--saffron-deep);
  background: var(--saffron-soft);
  border-color: rgba(192, 127, 29, 0.45);
  font-weight: 700;
}
.tag.flavor {
  color: var(--jade);
  background: var(--jade-soft);
  border-color: rgba(46, 125, 91, 0.35);
}
.origin {
  margin-top: 20px;
  padding: 24px 30px;
}
.section-head.inline {
  margin: 0 0 12px;
}
.story {
  margin: 0;
  font-size: 14.5px;
  line-height: 2.05;
  color: var(--ink);
  text-align: justify;
}
.signature {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px dashed var(--line-strong);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px;
}
.sig-label {
  font-size: 12px;
  color: var(--ink-faint);
}
.sig-chip {
  font-size: 12.5px;
  font-family: var(--font-serif);
  font-weight: 700;
  color: var(--chili);
  border: 1px dashed rgba(199, 62, 29, 0.5);
  padding: 2px 11px;
  border-radius: 5px;
  transform: rotate(-1deg);
  background: rgba(255, 251, 242, 0.6);
}
.dish-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}
</style>