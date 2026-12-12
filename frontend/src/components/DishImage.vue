<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { firstChar, placeholderGradient } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    src?: string | null
    name: string
    seed?: string
    rounded?: string
  }>(),
  { src: null, seed: '', rounded: '10px' }
)

const failed = ref(false)
watch(
  () => props.src,
  () => {
    failed.value = false
  }
)

const showImage = computed(() => !!props.src && !failed.value)
const gradient = computed(() => placeholderGradient(props.seed || props.name))
const char = computed(() => firstChar(props.name))
</script>

<template>
  <div class="dish-image" :style="{ borderRadius: rounded }">
    <img
      v-if="showImage"
      :src="src!"
      :alt="name"
      loading="lazy"
      @error="failed = true"
    />
    <div
      v-else
      class="placeholder"
      :style="{
        background: `linear-gradient(135deg, ${gradient[0]} 0%, ${gradient[1]} 100%)`
      }"
    >
      <span class="ph-char serif">{{ char }}</span>
      <span class="ph-ring" aria-hidden="true"></span>
    </div>
  </div>
</template>

<style scoped>
.dish-image {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: var(--paper-deep);
}
.dish-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}
.placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.placeholder::after {
  content: '';
  position: absolute;
  inset: 0;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='2'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23n)' opacity='0.12'/%3E%3C/svg%3E");
  mix-blend-mode: overlay;
}
.ph-char {
  font-size: clamp(34px, 4.2vw, 64px);
  color: rgba(255, 250, 240, 0.94);
  font-weight: 700;
  text-shadow: 0 2px 14px rgba(42, 33, 28, 0.35);
  z-index: 1;
}
.ph-ring {
  position: absolute;
  width: 62%;
  aspect-ratio: 1;
  max-width: 150px;
  border: 2px dashed rgba(255, 250, 240, 0.55);
  border-radius: 50%;
  transform: rotate(-8deg);
}
</style>