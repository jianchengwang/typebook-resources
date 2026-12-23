<template>
  <div class="choices" role="radiogroup" :aria-label="label">
    <label v-for="option in options" :key="option.value">
      <input type="radio" :name="groupId" :value="option.value" :checked="(model ?? 'english') === option.value" @change="model = option.value" />
      <span>{{ t(option.label) }}</span>
    </label>
  </div>
</template>
<script setup lang="ts">
import { useId } from 'vue'
import { useI18n } from '@/i18n'
import type { StoryLanguageMode } from '../utils/storybook'
defineProps<{ label: string }>()
const model = defineModel<StoryLanguageMode>()
const groupId = useId()
const { t } = useI18n()
const options = [{ value: 'english', label: 'English only' }, { value: 'bilingual', label: 'English + 中文' }] as const
</script>
<style scoped>
.choices { display: inline-flex; align-items: center; gap: 2px; padding: 3px; background: var(--tb-bg); border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 3px); color: var(--tb-muted); }
label { position: relative; cursor: pointer; }
input { position: absolute; inset: 0; opacity: 0; width: 100%; height: 100%; cursor: pointer; }
span { display: block; padding: .3rem .65rem; font: 400 .75rem/1.4 var(--tb-font-ui); border-radius: var(--tb-radius); }
input:checked + span { color: var(--tb-on-accent); background: var(--tb-accent); font-weight: 600; }
input:focus-visible + span { outline: 2px solid var(--tb-focus); outline-offset: 2px; }
label:hover input:not(:checked) + span { background: var(--tb-hover); color: var(--tb-text); }
@media (pointer: coarse) { span { min-height: 44px; display: grid; place-items: center; } }
</style>
