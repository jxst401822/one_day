<script setup lang="ts">
import { ref } from 'vue'

const props = withDefaults(
  defineProps<{
    modelValue: string[]
    placeholder?: string
    quickTags?: string[]
  }>(),
  {
    placeholder: '输入食材，回车添加…',
    quickTags: () => ['番茄', '鸡蛋', '葱', '土豆', '豆腐', '猪肉', '鸡肉', '青椒']
  }
)

const emit = defineEmits<{ (e: 'update:modelValue', v: string[]): void }>()

const draft = ref('')

function addTag(raw: string) {
  const name = raw.trim().replace(/\s+/g, ' ')
  if (!name) return
  if (props.modelValue.includes(name)) {
    draft.value = ''
    return
  }
  emit('update:modelValue', [...props.modelValue, name])
  draft.value = ''
}

function onEnter() {
  // 支持一次输入「西红柿 鸡蛋」或逗号分隔
  const parts = draft.value.split(/[,，、;；\s]+/).filter(Boolean)
  if (parts.length === 0) return
  const next = [...props.modelValue]
  for (const p of parts) {
    const name = p.trim()
    if (name && !next.includes(name)) next.push(name)
  }
  emit('update:modelValue', next)
  draft.value = ''
}

function remove(tag: string) {
  emit('update:modelValue', props.modelValue.filter((t) => t !== tag))
}

function toggleQuick(tag: string) {
  if (props.modelValue.includes(tag)) remove(tag)
  else addTag(tag)
}
</script>

<template>
  <div class="ingredient-input">
    <div class="tag-box" :class="{ empty: modelValue.length === 0 }">
      <transition-group name="tag-pop">
        <span v-for="tag in modelValue" :key="tag" class="ing-tag">
          {{ tag }}
          <button class="x" type="button" :aria-label="`删除 ${tag}`" @click="remove(tag)">×</button>
        </span>
      </transition-group>
      <input
        v-model="draft"
        class="draft"
        :placeholder="modelValue.length ? '继续添加…' : placeholder"
        @keyup.enter="onEnter"
        @blur="onEnter"
      />
    </div>
    <div class="quick">
      <span class="quick-label">常用：</span>
      <button
        v-for="tag in quickTags"
        :key="tag"
        type="button"
        class="quick-tag"
        :class="{ on: modelValue.includes(tag) }"
        @click="toggleQuick(tag)"
      >
        {{ tag }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.ingredient-input {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tag-box {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-height: 56px;
  padding: 10px 12px;
  background: var(--paper-card);
  border: 1.5px solid var(--line-strong);
  border-radius: 10px;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.tag-box:focus-within {
  border-color: var(--chili);
  box-shadow: 0 0 0 3px rgba(199, 62, 29, 0.15);
}
.ing-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px 4px 12px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  color: var(--jade);
  background: var(--jade-soft);
  border: 1px solid rgba(46, 125, 91, 0.4);
}
.ing-tag .x {
  border: none;
  background: rgba(46, 125, 91, 0.15);
  color: var(--jade);
  width: 17px;
  height: 17px;
  border-radius: 50%;
  cursor: pointer;
  font-size: 12px;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s, color 0.15s;
}
.ing-tag .x:hover {
  background: var(--danger);
  color: #fff;
}
.draft {
  flex: 1;
  min-width: 160px;
  border: none;
  outline: none;
  background: transparent;
  font-size: 14px;
  color: var(--ink);
  padding: 4px 2px;
  font-family: var(--font-body);
}
.draft::placeholder {
  color: var(--ink-faint);
}
.quick {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px;
}
.quick-label {
  font-size: 12px;
  color: var(--ink-faint);
}
.quick-tag {
  border: 1px dashed var(--line-strong);
  background: transparent;
  color: var(--ink-soft);
  font-size: 12px;
  padding: 3px 11px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.18s;
  font-family: var(--font-body);
}
.quick-tag:hover {
  border-color: var(--chili);
  color: var(--chili);
  transform: translateY(-1px);
}
.quick-tag.on {
  border-style: solid;
  border-color: var(--jade);
  background: var(--jade-soft);
  color: var(--jade);
  font-weight: 600;
}
.tag-pop-enter-active {
  transition: all 0.25s cubic-bezier(0.22, 1.4, 0.36, 1);
}
.tag-pop-leave-active {
  transition: all 0.18s ease;
}
.tag-pop-enter-from {
  opacity: 0;
  transform: scale(0.6);
}
.tag-pop-leave-to {
  opacity: 0;
  transform: scale(0.6);
}
</style>