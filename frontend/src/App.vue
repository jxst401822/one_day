<script setup lang="ts">
import { ref } from 'vue'
import NavBar from '@/components/NavBar.vue'
import TastingForm from '@/components/TastingForm.vue'

const globalTasting = ref(false)
</script>

<template>
  <NavBar @record="globalTasting = true" />
  <main>
    <router-view v-slot="{ Component }">
      <transition name="page" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>
  </main>

  <footer class="footer">
    <span class="stamp footer-seal">食</span>
    <p>One day 日食记 · 美食护照 —— 告诉我你吃过什么，我告诉你世界上还有哪些菜在等你。</p>
    <p class="tiny">Vue 3 · FastAPI · Elasticsearch · 百炼</p>
  </footer>

  <!-- 全局自定义打卡入口（导航栏「记一道菜」） -->
  <TastingForm v-model="globalTasting" />
</template>

<style scoped>
.footer {
  max-width: 1360px;
  margin: 0 auto;
  padding: 26px 32px 44px;
  display: flex;
  align-items: center;
  gap: 14px;
  border-top: 2px dashed var(--line-strong);
  color: var(--ink-faint);
  font-size: 12.5px;
}
.footer p {
  margin: 0;
}
.footer .tiny {
  margin-left: auto;
  font-size: 10.5px;
  letter-spacing: 0.14em;
}
.footer-seal {
  width: 34px;
  height: 34px;
  font-size: 15px;
  color: var(--ink-faint);
  transform: rotate(-8deg);
  flex: none;
}
</style>