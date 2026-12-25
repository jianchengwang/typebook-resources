<template>
  <section class="position-lab" :aria-label="copy.app">
    <header class="lab-top">
      <p class="kicker">{{ copy.badge }} <span>01</span></p>
      <h2 v-if="!standalone">{{ copy.title }}</h2>
      <h1 v-else>{{ copy.title }}</h1>
      <p>{{ copy.instructions }}</p>
    </header>
    <label v-if="standalone" class="scene-select">{{ copy.scene }}
      <select v-model="scene">
        <option value="key-box">{{ copy.keyBox }}</option>
        <option value="apple-basket">{{ copy.appleBasket }}</option>
        <option value="ball-crate">{{ copy.ballCrate }}</option>
      </select>
    </label>
    <div class="lab-body">
      <div ref="stage" class="position-stage" :class="scene" data-position-stage>
        <div class="guide" aria-hidden="true" v-for="target in placementIds" :key="target" :style="{top: pose[target]+'%'}" />
        <svg class="container-shape" viewBox="0 0 100 68" aria-hidden="true">
          <ellipse cx="51" cy="64" rx="47" ry="4" fill="#26483d" opacity=".14"/>
          <path d="M8 19 22 7h57l13 12-6 32-7 7H22l-7-7z" fill="var(--edge)" stroke="var(--edge)" stroke-width="2" stroke-linejoin="round"/>
          <path d="M8 19 22 7h57l13 12-12 13H20z" fill="var(--rim)" stroke="var(--edge)" stroke-width="2" stroke-linejoin="round"/>
          <path d="m16 19 9-8h50l10 8-7 8H22z" fill="var(--inside)"/>
          <path d="M16 34h69l-5 18-5 3H25l-5-3z" fill="var(--face)"/>
          <path d="M34 45h32" stroke="var(--edge)" stroke-opacity=".55" stroke-width="2.6" stroke-linecap="round"/>
          <path v-if="scene==='apple-basket'" d="M24 38v12M35 38v14M47 38v14M59 38v14M71 38v12" fill="none" stroke="var(--edge)" stroke-opacity=".4"/>
        </svg>
        <button type="button" class="lab-object" :class="{ 'is-dragging': !!drag, 'is-inside': at === 'in' && !drag }"
          :aria-label="copy.move" :style="objectStyle"
          @keydown.up.prevent="step(-1)" @keydown.down.prevent="step(1)"
          @keydown.esc="cancel"
          @click="tapObject"
          @pointerdown="grab" @pointermove="move" @pointerup="drop" @pointercancel="cancel" @lostpointercapture="cancel">
          <svg v-if="scene==='key-box'" viewBox="0 0 40 34" aria-hidden="true">
            <path d="M17 11h18v8h-5v4h-5v-4h-8A8 8 0 1 1 17 11Z" fill="#ffcf66" stroke="#834719" stroke-width="2.2" stroke-linejoin="round"/>
            <circle cx="10" cy="15" r="3.1" fill="#fff5d2" stroke="#834719" stroke-width="1.6"/>
          </svg>
          <svg v-else-if="scene==='apple-basket'" viewBox="0 0 40 34" aria-hidden="true">
            <path d="M20 12c-6-6-16-1-14 8 1 7 7 13 14 10 7 3 13-3 14-10 2-9-8-14-14-8z" fill="#fa836c" stroke="#7a3023" stroke-width="2"/>
            <path d="M20 12c0-7 2-9 6-11M21 8c1-5 6-7 11-5-3 5-7 6-11 5Z" fill="#64a985" stroke="#276746" stroke-width="1.7"/>
          </svg>
          <svg v-else viewBox="0 0 40 34" aria-hidden="true">
            <circle cx="20" cy="17" r="14" fill="#ffc26e" stroke="#844825" stroke-width="2"/>
            <path d="M9 9c12-3 21 4 22 14M17 4c-5 9-3 19 5 26M6 18c6 3 15 4 27-5" fill="none" stroke="#844825" stroke-width="1.6"/>
          </svg>
        </button>
        <div role="group" class="locations" :aria-label="copy.locations">
          <button v-for="target in placementIds" :key="target" :data-placement="target" type="button"
            :aria-pressed="at === target" :class="{ 'is-target': !!drag && target === dragTarget }"
            :style="{top:pose[target]+'%'}" @click="choose(target)"
            @keydown.up.prevent="moveBetween($event, -1)" @keydown.down.prevent="moveBetween($event, 1)">
            <span lang="en">{{ target }}</span><small>{{ copy[target] }}</small>
          </button>
        </div>
      </div>
      <div class="readout">
        <p class="sentence" aria-live="polite" aria-atomic="true" lang="en">The {{ objects[0] }} is <strong>{{ at }}</strong> the {{ objects[1] }}.</p>
        <p class="note">{{ copy[note] }}</p>
        <slot :sentence="sentence" />
      </div>
    </div>

  </section>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useActivityLanguage } from '@/composables/useActivityLanguage'
import { placementIds, pose, positionSentence, sceneObjects, type Placement, type PositionLab } from './lesson'
import { strings } from './strings'
const props = withDefaults(defineProps<{ input: PositionLab; visible?: boolean; standalone?: boolean }>(), { visible: true })
const { language } = useActivityLanguage()
const copy = computed(() => strings[language()] || strings.en)
const at = ref<Placement>(props.input.start), scene = ref(props.input.scene)
const stage = ref<HTMLElement>()
const objects = computed(() => sceneObjects[scene.value])
const note = computed(() => at.value === 'on' ? 'onNote' : at.value === 'in' ? 'inNote' : 'underNote')
const sentence = computed(() => positionSentence(scene.value, at.value))
const drag = ref<{ pointer: number; x: number; y: number; dx: number; dy: number; downX: number; downY: number; moved: boolean }>()
let ignoreClick = false
const objectTop = () => pose[at.value] + (at.value === 'on' ? 3 : 0)
const top = computed(() => drag.value ? drag.value.y - drag.value.dy : objectTop())
const dragTarget = computed(() => placementIds.reduce((a, b) => Math.abs(pose[b] - top.value) < Math.abs(pose[a] - top.value) ? b : a))
const objectStyle = computed(() => ({
  top: Math.min(92, Math.max(8, top.value)) + '%',
  left: (drag.value ? Math.min(79, Math.max(13, drag.value.x - drag.value.dx)) : 36) + '%',
}))
function choose(to: Placement) { at.value = to }
function step(delta: number) {
  choose(placementIds[Math.min(2, Math.max(0, placementIds.indexOf(at.value) + delta))])
}
function moveBetween(event: KeyboardEvent, delta: number) {
  const target = event.currentTarget as HTMLElement
  const pressed = placementIds.find(item => item === target.dataset.placement) || at.value
  choose(placementIds[Math.min(2, Math.max(0, placementIds.indexOf(pressed) + delta))])
  target.parentElement?.querySelector<HTMLButtonElement>('[data-placement="' + at.value + '"]')?.focus()
}
function coordinates(event: PointerEvent) {
  const rect = stage.value?.getBoundingClientRect()
  if (!rect || !rect.width || !rect.height) return
  return { x: 100 * (event.clientX - rect.left) / rect.width, y: 100 * (event.clientY - rect.top) / rect.height }
}
function grab(event: PointerEvent) {
  if (!props.visible || drag.value || !event.isPrimary || event.button !== 0) return
  const point = coordinates(event)
  if (!point) return
  ;(event.currentTarget as HTMLButtonElement).setPointerCapture(event.pointerId)
  ignoreClick = false
  drag.value = { pointer: event.pointerId, ...point, dx: point.x - 36, dy: point.y - objectTop(), downX: event.clientX, downY: event.clientY, moved: false }
}
function move(event: PointerEvent) {
  if (!drag.value || event.pointerId !== drag.value.pointer) return
  const point = coordinates(event)
  if (!point) return
  const moved = drag.value.moved || Math.hypot(event.clientX - drag.value.downX, event.clientY - drag.value.downY) >= 5
  if (moved) drag.value = { ...drag.value, ...point, moved }
}
function drop(event: PointerEvent) {
  if (!drag.value || event.pointerId !== drag.value.pointer) return
  move(event)
  if (drag.value.moved) {
    ignoreClick = true
    if (drag.value.x >= 0 && drag.value.x <= 100 && drag.value.y >= 0 && drag.value.y <= 100) choose(dragTarget.value)
  }
  drag.value = undefined
}
function cancel(event: PointerEvent | KeyboardEvent) {
  if (event.type === 'keydown' || (event as PointerEvent).pointerId === drag.value?.pointer) {
    ignoreClick = false
    drag.value = undefined
  }
}
function tapObject(event: MouseEvent) {
  if (ignoreClick && event.detail) { ignoreClick = false; return }
  choose(placementIds[(placementIds.indexOf(at.value) + 1) % placementIds.length])
}
watch(() => props.visible, value => {
  if (!value) { drag.value = undefined; ignoreClick = false }
})
</script>

<style scoped>
.position-lab {
  container-type: inline-size; display:grid; gap:1rem; min-width:0;
  color:var(--tb-text); border:1px solid var(--tb-border); background:var(--tb-card);
  border-radius:1.15rem; padding:clamp(.78rem, 3vw, 1.5rem); font:400 .92rem/1.5 var(--tb-font-ui);
}
.lab-top { display:grid; gap:.25rem; }
.lab-top p,.lab-top h1,.lab-top h2,.readout p { margin:0; }
.lab-top h1,.lab-top h2 { font-size:clamp(1.35rem, 4vw, 1.95rem); font-weight:740; letter-spacing:-.035em; }
.lab-top p:not(.kicker), .note { color:var(--tb-muted); }
.kicker { display:flex; gap:.55rem; align-items:center; color:var(--tb-accent); font-size:.72rem; font-weight:750; letter-spacing:.11em; }
.kicker span { border:1px solid var(--tb-border); border-radius:5px; padding:0 .3rem; }
.lab-body { display:grid; gap:.75rem; grid-template-columns:minmax(0,1fr); }
@container (min-width:37rem) { .lab-body { grid-template-columns:minmax(0,1.4fr) minmax(0,1fr); } }
.scene-select { display:flex; align-items:center; flex-wrap:wrap; gap:.5rem; align-self:start; color:var(--tb-muted); }
.scene-select select { color:var(--tb-text); background:var(--tb-card); border:1px solid var(--tb-border); border-radius:.55rem; padding:0 .55rem; min-height:44px; font:inherit; }
.position-stage {
  --edge:#3d6a59;--rim:#a9d2bc;--face:#82b09b;--inside:#668e7c;
  width:100%; min-width:0; min-height:220px; aspect-ratio:1.7; border-radius:.85rem; position:relative; isolation:isolate;
  background:radial-gradient(ellipse at 40% 45%,#f5fbef,#e1eee7); border:1px solid #c3d9cc;
}
.position-stage.apple-basket { --edge:#896548;--rim:#dfbd8d;--face:#cea575;--inside:#ac815b; }
.position-stage.ball-crate { --edge:#7b533f;--rim:#d7ab8e;--face:#c88867;--inside:#a47254; }
.guide { position:absolute; left:9%; right:27%; height:1px; border-top:1px dashed #9ab9ac; }
.container-shape { position:absolute; z-index:1; left:36%; top:52%; width:44%; max-height:56%; transform:translate(-50%,-50%); }
.lab-object {
  appearance:none; z-index:2; position:absolute; transform:translate(-50%,-50%); width:clamp(48px, 18cqw, 64px);
  height:48px; background:transparent; border:0; border-radius:.5rem; cursor:grab; touch-action:none;
  -webkit-user-select:none; user-select:none;
}
.lab-object svg { width:100%; height:100%; filter:drop-shadow(0 2px 1px #512e2040); }
.lab-object.is-dragging { z-index:4; cursor:grabbing; }
.lab-object.is-inside svg { transform:scale(.78); }
@media (prefers-reduced-motion:no-preference) { .lab-object:not(.is-dragging) { transition:top .15s ease,left .15s ease; } }
.locations button {
  position:absolute; z-index:3; right:5%; transform:translateY(-50%); min-height:44px; width:25%; min-width:65px;
  display:flex; flex-direction:column; align-items:center; justify-content:center; padding:2px 3px;
  border:1px solid #98b6a7; border-radius:9px; background:#f6fbf7; color:#26483d; text-align:center; line-height:1.22;
  cursor:pointer; font-family:inherit;
}
.locations button span { font-weight:740; font-size:.98rem; }
.locations button small { font-weight:530; font-size:.72rem; }
.locations button[aria-pressed=true],.locations button.is-target { color:#fff; background:#275c48; border-color:#275c48; }
.locations button:not([aria-pressed=true],.is-target):hover { background:#d5e9de; }
.readout {
  display:flex; flex-direction:column; justify-content:center; align-items:flex-start; min-width:0;
  gap:.5rem; padding:clamp(.85rem,4vw,1.3rem); border-radius:.85rem; background:var(--tb-hover);
  overflow-wrap:anywhere;
}
.readout .sentence { font-size:clamp(1.12rem,4.5cqw,1.55rem); font-weight:550; }
.sentence strong { color:var(--tb-accent); text-decoration:underline; text-decoration-thickness:2px; text-underline-offset:.16em; }
:where(button,select):focus-visible { outline:2px solid var(--tb-focus); outline-offset:2px; }
.position-stage button:focus-visible { outline-color:#144d37; }
</style>
