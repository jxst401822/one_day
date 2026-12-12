<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { useTastingsStore } from '@/stores/tastings'
import { useCuisinesStore } from '@/stores/cuisines'
import { todayStr } from '@/utils/format'
import type { Tasting, TastingPayload } from '@/types'

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    /** 库内菜品打卡上下文 */
    dish?: { dish_id: string; name_zh: string; cuisine_name?: string } | null
    /** 编辑已有打卡 */
    tasting?: Tasting | null
  }>(),
  { dish: null, tasting: null }
)

const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
  (e: 'saved'): void
}>()

const tastings = useTastingsStore()
const cuisines = useCuisinesStore()

const formRef = ref<FormInstance>()
const submitting = ref(false)
const stamped = ref(false)

const isEdit = computed(() => !!props.tasting)
/** 自定义菜：没有库内 dish_id（新打卡无 dish，或编辑一条 is_custom 记录） */
const isCustom = computed(() => !props.dish && (!props.tasting || !props.tasting.dish_id))
const fixedDishId = computed(() => props.dish?.dish_id ?? props.tasting?.dish_id ?? null)
const fixedDishName = computed(() => props.dish?.name_zh ?? props.tasting?.dish_name ?? '')

const form = reactive({
  dish_name: '',
  cuisine_id: '',
  eaten_at: todayStr(),
  city: '',
  place: '',
  rating: 5,
  note: ''
})

const rules = computed<FormRules>(() => ({
  dish_name: isCustom.value
    ? [{ required: true, message: '请填写菜名', trigger: 'blur' }]
    : [],
  cuisine_id: isCustom.value
    ? [{ required: true, message: '请选择菜系', trigger: 'change' }]
    : [],
  eaten_at: [{ required: true, message: '请选择日期', trigger: 'change' }],
  rating: [
    {
      required: true,
      validator: (_r, v, cb) => (v >= 1 && v <= 5 ? cb() : cb(new Error('请打分（1–5 星）'))),
      trigger: 'change'
    }
  ]
}))

watch(
  () => props.modelValue,
  async (open) => {
    if (!open) return
    stamped.value = false
    const t = props.tasting
    form.dish_name = t?.dish_name ?? props.dish?.name_zh ?? ''
    form.cuisine_id = t?.cuisine_id ?? ''
    form.eaten_at = t?.eaten_at ?? todayStr()
    form.city = t?.city ?? ''
    form.place = t?.place ?? ''
    form.rating = t?.rating ?? 5
    form.note = t?.note ?? ''
    formRef.value?.clearValidate()
    if (isCustom.value) await cuisines.ensureLoaded()
  }
)

function close() {
  emit('update:modelValue', false)
}

function optional(v: string): string | undefined {
  const s = v.trim()
  return s ? s : undefined
}

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  const payload: TastingPayload = {
    eaten_at: form.eaten_at,
    rating: form.rating,
    city: optional(form.city),
    place: optional(form.place),
    note: optional(form.note)
  }
  if (fixedDishId.value) {
    payload.dish_id = fixedDishId.value
  } else {
    payload.dish_name = form.dish_name.trim()
    payload.cuisine_id = form.cuisine_id
  }

  submitting.value = true
  try {
    if (isEdit.value && props.tasting) {
      await tastings.update(props.tasting.tasting_id, payload)
    } else {
      await tastings.create(payload)
    }
    stamped.value = true
    ElMessage.success(isEdit.value ? '打卡记录已更新' : '打卡成功，护照已盖章！')
    window.setTimeout(() => {
      emit('saved')
      close()
      stamped.value = false
    }, 1050)
  } catch {
    /* 错误消息已由 axios 拦截器统一弹出 */
  } finally {
    submitting.value = false
  }
}

const dialogTitle = computed(() =>
  isEdit.value ? '编辑打卡记录' : isCustom.value ? '记一道吃过的菜' : '我吃过这道菜'
)
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    :title="dialogTitle"
    width="540px"
    :close-on-click-modal="false"
    append-to-body
    class="tasting-dialog"
    @update:model-value="close"
  >
    <!-- 菜品上下文（登机牌样式） -->
    <div v-if="!isCustom" class="dish-strip">
      <span class="strip-seal stamp">{{ (fixedDishName || '菜').charAt(0) }}</span>
      <div class="strip-info">
        <b class="serif">{{ fixedDishName }}</b>
        <i>{{ dish?.cuisine_name || tasting?.cuisine_name || '' }}</i>
      </div>
      <span class="strip-no">NO.{{ (fixedDishId || '').slice(-6).toUpperCase() }}</span>
    </div>

    <el-form ref="formRef" :model="form" :rules="rules" label-width="82px" label-position="left">
      <template v-if="isCustom">
        <el-form-item label="菜名" prop="dish_name">
          <el-input v-model="form.dish_name" placeholder="例如：外婆做的红烧肉" maxlength="60" />
        </el-form-item>
        <el-form-item label="菜系" prop="cuisine_id">
          <el-select
            v-model="form.cuisine_id"
            placeholder="选择菜系"
            filterable
            :loading="cuisines.loading"
            style="width: 100%"
          >
            <el-option
              v-for="c in cuisines.list"
              :key="c.cuisine_id"
              :label="`${c.name_zh}（${c.country}）`"
              :value="c.cuisine_id"
            />
          </el-select>
        </el-form-item>
      </template>

      <el-form-item label="日期" prop="eaten_at">
        <el-date-picker
          v-model="form.eaten_at"
          type="date"
          value-format="YYYY-MM-DD"
          placeholder="选择日期"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="城市">
        <el-input v-model="form.city" placeholder="例如：成都" maxlength="40" />
      </el-form-item>
      <el-form-item label="餐厅/地点">
        <el-input v-model="form.place" placeholder="例如：巷口老店 / 家里" maxlength="60" />
      </el-form-item>
      <el-form-item label="评分" prop="rating">
        <el-rate
          v-model="form.rating"
          :texts="['难吃', '一般', '还行', '好吃', '绝了']"
          show-text
        />
      </el-form-item>
      <el-form-item label="感受">
        <el-input
          v-model="form.note"
          type="textarea"
          :rows="3"
          maxlength="300"
          show-word-limit
          placeholder="这一刻的味道、心情、同行的人…"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="submit">
        {{ isEdit ? '保存修改' : '盖章打卡' }}
      </el-button>
    </template>

    <!-- 盖章动画 -->
    <transition name="fade">
      <div v-if="stamped" class="stamp-overlay">
        <div class="big-stamp stamp stamp-slam">
          <span class="bs-char serif">已打卡</span>
          <span class="bs-name serif">{{ fixedDishName || form.dish_name }}</span>
          <span class="bs-date">{{ form.eaten_at }}</span>
        </div>
      </div>
    </transition>
  </el-dialog>
</template>

<style scoped>
.dish-strip {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 12px 14px;
  margin-bottom: 18px;
  border: 1px dashed var(--line-strong);
  border-radius: 9px;
  background:
    repeating-linear-gradient(45deg, rgba(233, 161, 59, 0.06) 0 10px, transparent 10px 20px),
    var(--paper-overlay);
}
.strip-seal {
  width: 44px;
  height: 44px;
  font-size: 20px;
  flex: none;
  transform: rotate(-8deg);
}
.strip-info {
  flex: 1;
  min-width: 0;
}
.strip-info b {
  display: block;
  font-size: 16px;
}
.strip-info i {
  font-style: normal;
  font-size: 12px;
  color: var(--ink-soft);
}
.strip-no {
  font-size: 10px;
  letter-spacing: 0.18em;
  color: var(--ink-faint);
  font-variant-numeric: tabular-nums;
}
.stamp-overlay {
  position: absolute;
  inset: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(247, 241, 229, 0.82);
  backdrop-filter: blur(2px);
  border-radius: 12px;
}
.big-stamp {
  width: 190px;
  height: 190px;
  flex-direction: column;
  gap: 4px;
  color: var(--chili);
  background: rgba(255, 251, 242, 0.55);
}
.bs-char {
  font-size: 34px;
  letter-spacing: 0.12em;
}
.bs-name {
  font-size: 15px;
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.bs-date {
  font-size: 11px;
  letter-spacing: 0.14em;
  font-family: var(--font-body);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>