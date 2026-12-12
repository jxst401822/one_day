<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { fetchHealth } from '@/api/health'
import type { HealthResponse } from '@/types'

defineEmits<{ (e: 'record'): void }>()

const health = ref<HealthResponse | null>(null)
const healthFailed = ref(false)

const links = [
  { to: '/', label: '首页', en: 'Home' },
  { to: '/search', label: '搜索', en: 'Search' },
  { to: '/cuisines', label: '菜系', en: 'Cuisines' },
  { to: '/fridge', label: '冰箱', en: 'Fridge' },
  { to: '/passport', label: '护照', en: 'Passport' },
  { to: '/ask', label: '问答', en: 'Ask' }
]

onMounted(async () => {
  try {
    health.value = await fetchHealth(true)
  } catch {
    healthFailed.value = true
  }
})
</script>

<template>
  <header class="nav">
    <div class="nav-inner">
      <router-link to="/" class="brand">
        <span class="brand-seal stamp">食</span>
        <span class="brand-text">
          <b class="serif">日食记 · 美食护照</b>
          <i>ONE DAY · FOOD PASSPORT</i>
        </span>
      </router-link>

      <nav class="links">
        <router-link
          v-for="l in links"
          :key="l.to"
          :to="l.to"
          class="link"
          :class="{ active: $route.path === l.to || (l.to !== '/' && $route.path.startsWith(l.to)) }"
        >
          {{ l.label }}
        </router-link>
      </nav>

      <div class="right">
        <el-tooltip
          :content="health ? `Elasticsearch ${health.es_version} · 菜品 ${health.indices?.fp_dishes ?? '—'} 道` : healthFailed ? '后端未连接（localhost:8000）' : '正在检查后端…'"
          placement="bottom"
        >
          <span class="health" :class="{ ok: health && !healthFailed, bad: healthFailed }">
            <i class="dot" />
            {{ healthFailed ? '后端离线' : health ? 'ES 在线' : '检测中' }}
          </span>
        </el-tooltip>
        <el-button type="primary" round size="small" class="record-btn" @click="$emit('record')">
          ＋ 记一道菜
        </el-button>
      </div>
    </div>
  </header>
</template>

<style scoped>
.nav {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--nav-h);
  z-index: 100;
  background: rgba(247, 241, 229, 0.88);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
  box-shadow: 0 2px 14px rgba(42, 33, 28, 0.06);
}
.nav::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -3px;
  height: 3px;
  background: repeating-linear-gradient(90deg, var(--chili) 0 14px, transparent 14px 22px);
  opacity: 0.35;
  pointer-events: none;
}
.nav-inner {
  max-width: 1360px;
  height: 100%;
  margin: 0 auto;
  padding: 0 32px;
  display: flex;
  align-items: center;
  gap: 28px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  color: var(--ink);
}
.brand-seal {
  width: 38px;
  height: 38px;
  font-size: 18px;
  transform: rotate(-8deg);
  flex: none;
  transition: transform 0.3s cubic-bezier(0.22, 1.4, 0.36, 1);
}
.brand:hover .brand-seal {
  transform: rotate(4deg) scale(1.06);
}
.brand-text b {
  display: block;
  font-size: 16.5px;
  letter-spacing: 0.04em;
  line-height: 1.2;
}
.brand-text i {
  font-style: normal;
  font-size: 8.5px;
  letter-spacing: 0.3em;
  color: var(--ink-faint);
}
.links {
  display: flex;
  gap: 4px;
  flex: 1;
}
.link {
  position: relative;
  padding: 7px 14px;
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-soft);
  border-radius: 7px;
  transition: color 0.18s, background 0.18s;
}
.link:hover {
  color: var(--chili);
  background: rgba(199, 62, 29, 0.07);
}
.link.active {
  color: var(--chili);
}
.link.active::after {
  content: '';
  position: absolute;
  left: 14px;
  right: 14px;
  bottom: 1px;
  height: 3px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--chili), var(--saffron));
}
.right {
  display: flex;
  align-items: center;
  gap: 14px;
}
.health {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: var(--ink-faint);
  letter-spacing: 0.06em;
  cursor: default;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--ink-faint);
}
.health.ok .dot {
  background: var(--jade);
  box-shadow: 0 0 0 3px rgba(46, 125, 91, 0.18);
}
.health.bad .dot {
  background: var(--danger);
  box-shadow: 0 0 0 3px rgba(166, 27, 27, 0.15);
}
.record-btn {
  font-weight: 700;
  letter-spacing: 0.04em;
}
</style>