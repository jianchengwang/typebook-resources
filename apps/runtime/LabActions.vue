<template>
  <div class="lab-actions">
    <button type="button" @click="read">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path v-if="isSpeaking" d="M7 7h10v10H7z" />
        <path v-else d="M4 9h4l5-4v14l-5-4H4zM16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12" />
      </svg>{{ teach(isSpeaking ? 'Stop speaking' : 'Read aloud') }}
    </button>
    <button type="button" @click="typeAlong">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="3"/><path d="M6 9h.1M10 9h.1M14 9h.1M18 9h.1M6 12h.1M10 12h.1M14 12h.1M18 12h.1M9 15h6"/></svg>
      {{ teach('Type along') }}
    </button>
  </div>
  <p v-if="error" role="status">{{ teach(error) }}</p>
  <CompanionTyping v-if="typing && visible" :text="typing" :title="label" :source="label" back-label="Back to activity" :ephemeral="true" @close="typing = ''" />
</template>
<script setup lang="ts">
import { defineAsyncComponent, onBeforeUnmount, ref, watch } from 'vue'
import { useActivityLanguage } from '@/composables/useActivityLanguage'
import { useYukiTTSPlayback } from '@/composables/useYukiTTSPlayback'
const CompanionTyping = defineAsyncComponent(() => import('@/components/study/CompanionTyping.vue'))
const props = defineProps<{ sentence:string; label:string; visible:boolean }>()
const { teach } = useActivityLanguage()
const { isSpeaking, toggleSpeak, stopSpeaking, error } = useYukiTTSPlayback()
const typing = ref('')
function current() {
  const text = props.sentence.trim()
  return props.visible && /^[A-Za-z0-9][A-Za-z0-9 .,'’-]{0,159}$/u.test(text) ? text : ''
}
function read() {
  const text = current()
  if (text) void toggleSpeak(text)
}
function typeAlong() {
  const text = current()
  if (text) { void stopSpeaking(); typing.value = text }
}
watch(() => props.sentence, () => { void stopSpeaking() })
watch(() => props.visible, value => { if (!value) { typing.value = ''; void stopSpeaking() } })
onBeforeUnmount(() => { void stopSpeaking() })
</script>
<style scoped>
.lab-actions { display:flex; align-items:center; flex-wrap:wrap; gap:.35rem; margin-top:.35rem; }
.lab-actions button { display:inline-flex; align-items:center; gap:.3rem; padding:.32rem .56rem; min-height:44px; border:1px solid var(--tb-border); border-radius:.62rem; background:var(--tb-card); color:var(--tb-text); font:500 .79rem/1.2 var(--tb-font-ui); cursor:pointer; }
.lab-actions button:hover { border-color:var(--tb-accent); }
.lab-actions svg { width:17px; height:17px; stroke:currentColor; stroke-width:1.65; stroke-linecap:round; stroke-linejoin:round; fill:none; }
.lab-actions button:focus-visible { outline:2px solid var(--tb-focus); outline-offset:2px; }
</style>
