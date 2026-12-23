<template>
  <section class="video-stage" :aria-label="t('Video subtitles')">
    <div class="frame" :class="{ portrait: orientation === 'portrait' }">
      <canvas ref="canvas" :width="layout.width" :height="layout.height" :aria-label="caption" role="img"></canvas>
      <span class="scene">{{ t('Page {number} of {total}', { number, total: book.pages.length }) }}</span>
    </div>
    <div v-if="book.subtitleMode === 'bilingual' && coverage.total" role="status" class="coverage" :class="{ review: coverage.bilingual < coverage.total }">
      <p>{{ t('Bilingual subtitles: {count} of {total} text pages.', { count: coverage.bilingual, total: coverage.total }) }}</p>
      <p v-if="coverage.missing.length">
        {{ t('English only · Missing Chinese:') }}
        <button v-for="n in coverage.missing" :key="n" type="button" @click="emit('review', n - 1)">{{ t('Page {number}', { number: n }) }}</button>
      </p>
      <p v-if="coverage.review.length">
        {{ t('English subtitles only on pages awaiting review: {pages}.', { pages: coverage.review.join(', ') }) }}
        <button type="button" @click="emit('review', coverage.review[0] - 1)">{{ t('Review translation') }}</button>
      </p>
    </div>
    <p v-if="cues.some(cue => cue.review)" class="review" role="status">{{ t('Check subtitle alignment. Put each Chinese translation on a separate line in English sentence order.') }}
      <button @click="emit('review', number - 1)">{{ t('Review translation') }}</button>
    </p>
    <div class="controls">
      <StoryLanguageChoice v-model="mode" :label="t('Video subtitles')" />
      <div class="cue-controls">
        <button :disabled="index === 0" :aria-label="t('Previous subtitle')" @click="index--">‹</button>
        <span aria-live="polite">{{ t('Subtitle {current} of {total}', { current: screens.length ? index + 1 : 0, total: screens.length }) }}</span>
        <button :disabled="index + 1 >= screens.length" :aria-label="t('Next subtitle')" @click="index++">›</button>
      </div>
      <StorybookVideoExport :book="book" :disabled="disabled" />
    </div>
    <p v-if="artError" role="alert">{{ t('Could not load the selected image.') }}</p>
  </section>
</template>
<script setup lang="ts">
import { computed, ref, shallowRef, watch, watchEffect } from 'vue'
import { useI18n } from '@/i18n'
import type { Storybook, StoryPage, StoryLanguageMode } from '../utils/storybook'
import { drawSceneArt, drawSceneCaption, sceneCaptionCues, sceneLayout } from '../utils/storybookCaptions'
import { publishedTranslation, subtitleCoverage } from '../utils/storyTranslation'
import StoryLanguageChoice from './StoryLanguageChoice.vue'
import StorybookVideoExport from './StorybookVideoExport.vue'

const props = defineProps<{ book: Storybook; page: StoryPage; number: number; disabled: boolean }>()
const emit = defineEmits<{ review: [index: number] }>()
const coverage = computed(() => subtitleCoverage(props.book.pages))
const mode = defineModel<StoryLanguageMode>()
const { t } = useI18n()
const canvas = ref<HTMLCanvasElement | null>(null), image = shallowRef<HTMLImageElement | null>(null)
const artError = ref(false), index = ref(0)
const orientation = computed(() => props.book.orientation ?? 'landscape')
const layout = computed(() => sceneLayout(orientation.value))
const cues = computed(() => sceneCaptionCues(props.page.text, orientation.value,
  props.book.subtitleMode === 'bilingual' ? publishedTranslation(props.page) : ''))
const screens = computed(() => cues.value.flatMap(cue =>
  (cue.chinese.length ? cue.chinese : [[]]).map(chinese => ({ lines: cue.lines, chinese }))))
watch([screens, () => props.page.id], () => { index.value = 0 }, { flush: 'sync' })
const caption = computed(() => [...(screens.value[index.value]?.lines ?? []), ...(screens.value[index.value]?.chinese ?? [])].join(' '))
watch(() => props.page.image, async (src, _, cleanup) => {
  let current = true
  cleanup(() => { current = false })
  image.value = null
  artError.value = false
  if (!src) return
  const next = new Image()
  next.src = src
  try { await next.decode(); if (current) image.value = next }
  catch { if (current) artError.value = true }
}, { immediate: true })
watchEffect(() => {
  const context = canvas.value?.getContext('2d')
  if (!context) return
  drawSceneArt(context, image.value, layout.value)
  const screen = screens.value[index.value]
  if (screen) drawSceneCaption(context, screen.lines, orientation.value, !!props.page.image, screen.chinese)
}, { flush: 'post' })
</script>
<style scoped>
.video-stage { max-width: 57.5rem; margin-inline: auto; display: grid; gap: 1.125rem; }
.frame { width: 100%; margin: auto; position: relative; overflow: hidden; border-radius: 14px; background: #101115; box-shadow: var(--tb-shadow-float); }
.frame.portrait { max-width: min(100%, 35dvh); }
canvas { display: block; width: 100%; }
.scene { position: absolute; top: .875rem; left: 1rem; padding: .25rem .65rem; border-radius: 2rem; background: #101115be; color: white; font: .75rem/1.5 ui-monospace, monospace; }
.controls { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .75rem; padding: .875rem 1.125rem; border-radius: calc(var(--tb-radius) + 4px); border: 1px solid var(--tb-border); background: var(--tb-panel); color: var(--tb-text); }
.cue-controls { display: flex; gap: .5rem; align-items: center; font-size: .75rem; }
.cue-controls button { width: 2.25rem; min-height: 2.25rem; border-radius: 50%; background: var(--tb-hover); font-size: 1.125rem; }
button:disabled { opacity: .4; }
.coverage { display: grid; gap: .25rem; }
.coverage button { margin-inline-start: .35rem; padding-block: .25rem; }
.review p { color: inherit; }
.review { padding: .75rem; border-radius: var(--tb-radius); background: color-mix(in srgb, var(--tb-warning) 10%, var(--tb-panel)); color: var(--tb-warning); }
.review button { color: var(--tb-accent); text-decoration: underline; text-underline-offset: .16em; }
p { font-size: .8125rem; color: var(--tb-muted); }
</style>
