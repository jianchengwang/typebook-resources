<template>
  <component :is="screen" v-if="screen" :input="lesson.input" :standalone="standalone" :visible="visible">
    <template #default="{ sentence }">
      <LabActions :sentence="sentence" :label="label" :visible="visible" />
    </template>
  </component>
  <p v-else role="status">{{ teach('This activity could not load. Ask for a shorter one.') }}</p>
</template>
<script setup lang="ts">
import { computed, defineAsyncComponent, defineComponent, h } from 'vue'
import { useActivityLanguage } from '@/composables/useActivityLanguage'
import { labEntry, type LabLesson } from './labs'
import { labViews } from './labViews'
import LabActions from './LabActions.vue'

const props = withDefaults(defineProps<{ lesson: LabLesson; standalone?:boolean; visible?:boolean }>(), { visible:true })
const { language, teach } = useActivityLanguage()
const unavailable = defineComponent({ setup: () => () => h('p', { role: 'status' }, teach('This activity could not load. Ask for a shorter one.')) })
const screen = computed(() => {
  if (!Object.hasOwn(labViews, props.lesson.app)) return
  return defineAsyncComponent({ loader: labViews[props.lesson.app], errorComponent: unavailable, timeout: 15_000 })
})
const label = computed(() => labEntry(props.lesson.app)?.local[language()]?.app || 'TypeBook')
</script>
