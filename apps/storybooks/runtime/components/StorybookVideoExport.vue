<template>
  <div class="video-export">
    <fieldset :disabled="running">
      <label>{{ t('Narration engine') }}
        <select v-model="engine">
          <option v-for="item in engines" :key="item.id" :value="item.id">{{ item.name }}</option>
          <option value="cloud" :disabled="!models.length">{{ t('Speech model') }}</option>
        </select>
      </label>
      <template v-if="engine === 'cloud'">
        <label>{{ t('Speech model') }}
          <select v-model="profile">
            <option v-for="item in models" :key="item.id" :value="item.id">{{ [item.name,item.model].filter(Boolean).join(' · ') }}</option>
          </select>
        </label>
        <label>{{ t('Voice ID') }}<input v-model.trim="voiceId" maxlength="128"></label>
      </template>
      <label v-else>{{ t('Narrator voice') }}
        <select v-model="voiceId">
          <option v-for="item in voices" :key="item.id" :value="item.id">{{ item.name }}</option>
        </select>
      </label>
      <button type="button" :disabled="!voiceId" @click="audition">{{ t(listening ? 'Stop preview' : 'Preview voice') }}</button>
      <label class="sound"><input type="checkbox" v-model="sound">{{ t('Page sound') }}</label>
    </fieldset>
    <small v-if="engine === 'cloud'">{{ t('Voice preview and export may incur charges. Local voices take over if export narration fails.') }}</small>
    <small v-else-if="!models.length">{{ t('To use a speech model, enable video export for it in Voice settings.') }}</small>
    <button class="export" v-if="!url && !running" type="button" :disabled="disabled || !voiceId" @click="generate">{{ t('Export MP4 video') }}</button>
    <template v-if="running">
      <span role="status">{{ t('Creating video · page {page} of {total}', { page: currentPage, total: book.pages.length }) }}</span>
      <button type="button" @click="cancel">{{ t('Cancel') }}</button>
    </template>
    <button v-if="url" type="button" @click="preview?.showModal()">{{ t('Preview MP4') }}</button>
    <dialog ref="preview" @close="player?.pause()">
      <video v-if="url" ref="player" :src="url" controls playsinline preload="metadata" :aria-label="book.title"></video>
      <form method="dialog"><a :href="url" :download="filename">{{ t('Download MP4 video') }}</a><button>{{ t('Close') }}</button></form>
    </dialog>
    <a v-if="url" :href="url" :download="filename">{{ t('Download MP4 video') }}</a>
    <span v-if="voice && !error" role="status">{{ t('Video narration · {engine}', { engine: voice }) }}</span>
    <span v-if="error" role="alert">{{ t(error, { page: currentPage }) }}</span>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from '@/i18n'
import { videoVoiceProfiles } from '@/platform/appModels'
import { getReadingAudioContext, listReadingEngines } from '@/platform/appVoices'
import { changeReadingEngine, readReadingSettings } from '../../../utils/ttsSettings'
import { makeNarrator, exportStorybookVideo, type VideoOptions } from '../utils/storybookVideo'
import type { Storybook } from '../utils/storybook'

const props = defineProps<{ book: Storybook; disabled: boolean }>()
const emit = defineEmits<{ start: [] }>()
const { t } = useI18n()
const preview = ref<HTMLDialogElement>(), player = ref<HTMLVideoElement>()
const voice = ref('')
const running = ref(false), currentPage = ref(1), url = ref(''), error = ref('')
const filename = computed(() => `${props.book.title.trim().replace(/[<>:"/\\|?*]/g, '_') || 'storybook'}.mp4`)
let controller: AbortController | null = null
const engines = listReadingEngines(true)
const models = videoVoiceProfiles()
const defaults = readReadingSettings()
const active = models.find(m => m.active)
const engine = ref<VideoOptions['engine']>(active ? 'cloud' : engines.find(e => e.id === defaults.engine)?.id ?? engines[0].id)
const profile = ref((active ?? models[0])?.id || '')
const voices = computed(() => engines.find(e => e.id === engine.value)?.voices || [])
const voiceId = ref(''), sound = ref(true), listening = ref(false)
const options = (): VideoOptions => ({engine: engine.value, profile: profile.value, voice: voiceId.value, sound: sound.value})
watch([engine, profile], () => {
  voiceId.value = engine.value === 'cloud' ? models.find(m => m.id === profile.value)?.voice || ''
    : changeReadingEngine(defaults, engine.value).voiceId
}, { immediate: true })
let sample: AudioBufferSourceNode | undefined
let trial: AbortController | undefined
function stopSample() {
  trial?.abort()
  trial = undefined
  sample?.stop()
  sample = undefined
  listening.value = false
}
async function audition() {
  if (listening.value) return stopSample()
  const request = trial = new AbortController()
  error.value = ''
  listening.value = true
  try {
    const audio = getReadingAudioContext()
    if (!audio) throw new Error()
    await audio.resume()
    const synth = makeNarrator(request.signal, options(), undefined, true)
    const buffer = await synth('Once upon a time, a light shone across the sea.')
    request.signal.throwIfAborted()
    sample = audio.createBufferSource()
    sample.buffer = buffer
    sample.connect(audio.destination)
    sample.onended = () => { if (trial === request) stopSample() }
    sample.start()
  } catch {
    if (!request.signal.aborted) {
      stopSample()
      error.value = 'Voice preview failed. Check the selected voice.'
    }
  }
}
function cancel() {
  stopSample()
  preview.value?.close()
  controller?.abort()
  controller = null
  running.value = false
  if (url.value) URL.revokeObjectURL(url.value)
  url.value = ''
  voice.value = ''
  error.value = ''
}
onBeforeUnmount(cancel)
watch([engine, profile, voiceId, sound, () => props.book.pages, () => props.book.orientation, () => props.book.title, () => props.book.subtitleMode], cancel, { deep: true })
async function generate() {
  if (running.value || props.disabled) return
  stopSample()
  emit('start')
  const request = controller = new AbortController()
  running.value = true
  currentPage.value = 1
  voice.value = ''
  error.value = ''
  try {
    request.signal.throwIfAborted()
    const blob = await exportStorybookVideo(props.book, request.signal, page => { currentPage.value = page }, name => { voice.value = name }, options())
    if (!request.signal.aborted) url.value = URL.createObjectURL(blob)
  } catch (cause) {
    if (!request.signal.aborted) {
      const message = cause instanceof Error ? cause.message : ''
      error.value = ['Video encoder unavailable. Save your work and refresh the page.',
        'No narration available on page {page}. Check the English text and local reading engines.',
        'Cannot read the illustration on page {page}. Replace it and retry.', 'This browser cannot encode an MP4 video. Try another browser or device.', 'Add English narration to at least one page before exporting.', 'Shorten the Chinese translation on page {page} to fit the English narration.'].includes(message)
        ? message : 'Video encoding failed on page {page}. Try another browser or device.'
    }
  } finally {
    if (controller === request) { controller = null; running.value = false }
  }
}
</script>

<style scoped>
dialog { margin: auto; padding: .75rem; background: var(--tb-panel); border-radius: 1rem; }
dialog::backdrop { background: #101115ba; }
video { width: min(84vw, 60rem); max-height: 74dvh; background: black; }
form { display: flex; justify-content: space-between; margin-top: .75rem; }
.video-export { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; font-size: .8125rem; }
.video-export button, .video-export a { padding: .5rem .75rem; background: var(--tb-card); border: 1px solid var(--tb-border); border-radius: var(--tb-radius); color: var(--tb-accent); }
.video-export { width:100%; border-top:1px solid var(--tb-border); padding-top:.85rem; }
fieldset { width:100%; display:flex; flex-wrap:wrap; align-items:end; gap:.75rem; padding:0; margin:0; border:none; min-width:0 }
fieldset label { display:grid; gap:.35rem; min-width:0; max-width:100% }
fieldset select, fieldset input:not([type]) { min-width:0; max-width:100%; color:inherit; background:var(--tb-card); padding:0 .6rem; border:1px solid var(--tb-border); border-radius:.55rem; height:2.35rem }
fieldset input:not([type]) { width:9rem }
fieldset .sound { display:flex; align-items:center; min-height:2.35rem; accent-color:var(--tb-accent) }
small { flex:1 1 14rem; font-size:.75rem; opacity:.8 }
.video-export .export { margin-inline-start:auto; background:var(--tb-accent); color:white }
</style>
