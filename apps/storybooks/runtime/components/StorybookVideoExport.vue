<template>
  <div class="video-export">
    <button v-if="!url && !running" type="button" :disabled="disabled" @click="generate">{{ t('Export MP4 video') }}</button>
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
import { exportStorybookVideo } from '../utils/storybookVideo'
import type { Storybook } from '../utils/storybook'

const props = defineProps<{ book: Storybook; disabled: boolean }>()
const emit = defineEmits<{ start: [] }>()
const { t } = useI18n()
const preview = ref<HTMLDialogElement>(), player = ref<HTMLVideoElement>()
const voice = ref('')
const running = ref(false), currentPage = ref(1), url = ref(''), error = ref('')
const filename = computed(() => `${props.book.title.trim().replace(/[<>:"/\\|?*]/g, '_') || 'storybook'}.mp4`)
let controller: AbortController | null = null
function cancel() {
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
watch([() => props.book.pages, () => props.book.orientation, () => props.book.title, () => props.book.subtitleMode], cancel, { deep: true })
async function generate() {
  if (running.value || props.disabled) return
  emit('start')
  const request = controller = new AbortController()
  running.value = true
  currentPage.value = 1
  voice.value = ''
  error.value = ''
  try {
    request.signal.throwIfAborted()
    const blob = await exportStorybookVideo(props.book, request.signal, page => { currentPage.value = page }, name => { voice.value = name })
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
</style>
