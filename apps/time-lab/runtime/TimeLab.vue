<template>
  <section class="time-lab" :aria-label="copy.app">
    <header>
      <p class="kicker">{{ copy.badge }} <span>02</span></p>
      <h2 v-if="!standalone">{{ copy.title }}</h2>
      <h1 v-else>{{ copy.title }}</h1>
      <p>{{ copy.instructions }}</p>
    </header>
    <label v-if="standalone" class="scene-select">{{ copy.scene }}
      <select v-model="scene">
        <option value="home">{{ copy.home }}</option>
        <option value="study">{{ copy.study }}</option>
      </select>
    </label>
    <div class="timeline-lab">
      <div class="timeline-display" aria-hidden="true">
        <div class="timeline-rule"><div class="time-span" :class="{ continuing }"></div></div>
        <div class="timeline-marks"><span>{{ line.year }}</span><span>{{ line.end }}</span><span>{{ copy.now }}</span></div>
      </div>
      <input class="time-end" type="range" min="0" max="1" step="1" :value="continuing ? 1 : 0"
        :aria-label="copy.instructions" :aria-valuetext="continuing ? copy.ongoing : copy.ended"
        @input="period = ($event.target as HTMLInputElement).value === '1' ? 'ongoing' : 'ended'" />
      <div class="period-options">
        <button type="button" :aria-pressed="!continuing" @click="period = 'ended'">{{ copy.ended }}</button>
        <button type="button" :aria-pressed="continuing" @click="period = 'ongoing'">{{ copy.ongoing }}</button>
      </div>
    </div>
    <div class="time-readout">
      <p class="sentence" aria-live="polite" aria-atomic="true" lang="en">{{ line.prefix }} <strong>{{ line.predicate }}</strong> <b>{{ line.time }}</b>.</p>
      <p>{{ continuing ? copy.continuing : copy.completed }}</p>
      <slot :sentence="line.sentence" />
    </div>
  </section>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useActivityLanguage } from '@/composables/useActivityLanguage'
import { timeExample, type Period, type TimeLab } from './lesson'
import { strings } from './strings'
const props = defineProps<{ input: TimeLab; visible?: boolean; standalone?: boolean }>()
const { language } = useActivityLanguage()
const copy = computed(() => strings[language()] || strings.en)
const scene = ref(props.input.scene)
const period = ref<Period>(props.input.start)
const continuing = computed(() => period.value === 'ongoing')
const line = computed(() => timeExample(scene.value, period.value))
</script>
<style scoped>
.time-lab {
  container-type:inline-size; display:grid; gap:1rem; min-width:0;
  color:var(--tb-text); border:1px solid var(--tb-border); background:var(--tb-card);
  border-radius:1.15rem; padding:clamp(.78rem,3vw,1.5rem); font:400 .92rem/1.5 var(--tb-font-ui);
}
header { display:grid; gap:.25rem; }
header p, header h1, header h2, .time-readout p { margin:0; }
header h1, header h2 { font-size:clamp(1.35rem,4vw,1.95rem); font-weight:740; letter-spacing:-.035em; }
header p:not(.kicker), .time-readout p:not(.sentence) { color:var(--tb-muted); }
.kicker { display:flex; gap:.55rem; align-items:center; color:var(--tb-accent); font-size:.72rem; font-weight:750; letter-spacing:.11em; }
.kicker span { border:1px solid var(--tb-border); border-radius:5px; padding:0 .3rem; }
.scene-select { display:flex; align-items:center; flex-wrap:wrap; gap:.5rem; color:var(--tb-muted); }
.scene-select select { color:var(--tb-text); background:var(--tb-card); border:1px solid var(--tb-border); border-radius:.55rem; padding:0 .55rem; min-height:44px; font:inherit; }
.timeline-lab { border-radius:.85rem; background:#ecf2ff; color:#18364f; padding:clamp(.65rem,3vw,1.2rem); }
.timeline-display { padding:.75rem .4rem .25rem; }
.timeline-rule { height:.5rem; border-radius:.25rem; background:#c5d3ea; }
.time-span { position:relative; width:50%; height:100%; border-radius:inherit; background:#24659a; }
.time-span::after { content:''; position:absolute; width:1.1rem; height:1.1rem; top:-.3rem; right:-.38rem; border:2px solid #ecf2ff; border-radius:50%; background:#24659a; }
.time-span.continuing { width:100%; background:#215d46; }
.time-span.continuing::after { background:#215d46; }
@media (prefers-reduced-motion:no-preference) { .time-span { transition:width .2s ease; } }
.timeline-marks { margin-top:.65rem; display:grid; grid-template-columns:1fr 1fr 1fr; color:#2b4d66; font-weight:650; }
.timeline-marks span:nth-child(2) { text-align:center; }
.timeline-marks span:nth-child(3) { text-align:end; }
.time-end { width:50%; min-height:44px; margin:0 0 0 50%; display:block; cursor:pointer; accent-color:#24659a; }
.period-options { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.35rem; }
.period-options button {
  min-height:44px; border:1px solid #8aa3ca; border-radius:.65rem; color:#18364f; background:#fff; cursor:pointer; padding:.3rem .5rem; font:600 .85rem/1.25 var(--tb-font-ui);
}
.period-options button[aria-pressed=true] { background:#1c577e; border-color:#1c577e; color:#fff; }
.timeline-lab :where(button,input):focus-visible { outline:2px solid #18364f; outline-offset:2px; }
.scene-select select:focus-visible { outline:2px solid var(--tb-focus); outline-offset:2px; }
.time-readout { display:grid; gap:.4rem; min-width:0; border-radius:.85rem; background:var(--tb-hover); padding:clamp(.85rem,4vw,1.3rem); }
.time-readout .sentence { overflow-wrap:anywhere; font-size:clamp(1.12rem,4.5cqw,1.55rem); font-weight:520; }
.sentence strong { color:var(--tb-accent); text-decoration:underline; text-underline-offset:.16em; }
.sentence b { font-weight:650; }
</style>
