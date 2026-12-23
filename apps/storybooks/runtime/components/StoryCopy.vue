<template>
  <dialog ref="panel" aria-labelledby="copy-title" class="story-copy" @close="emit('close')">
    <header>
      <h2 id="copy-title" ref="heading" tabindex="-1">{{ t('Type this page') }}</h2>
      <button type="button" class="btn-secondary" @click="panel?.close()">{{ t('Back to story') }}</button>
    </header>
    <div class="copy-content">
      <p v-if="stale" role="alert">{{ t('This page or profile changed. Keep a copy of any unsaved story edits, then reload.') }}</p>
      <p v-else-if="!ready" role="status">{{ t('Loading…') }}</p>
      <template v-else>
        <p class="context">{{ source.title || t('Untitled story') }} · {{ t('Page {number}', { number: source.index + 1 }) }}</p>
        <p v-if="!lines.length" class="mt-3">{{ t('Add English text to this page to start practicing.') }}</p>
        <template v-else-if="mode === 'choose'">
          <p class="mt-3">{{ t('Copy the whole page or pick sentences. This round stays separate from your typing history and disappears when you close it.') }}</p>
          <div class="actions mt-4">
            <button type="button" class="btn-secondary" :disabled="busy || selection.length === lines.length" @click="selection = lines.map(line => line.index)">{{ t('Select all') }}</button>
            <button type="button" class="btn-ghost" :disabled="busy || !selection.length" @click="selection = []">{{ t('Clear selection') }}</button>
          </div>
          <fieldset :disabled="busy">
            <legend class="context">{{ t('{count} selected', { count: selection.length }) }}</legend>
            <label v-for="line in lines" :key="line.index">
              <input v-model="selection" type="checkbox" :value="line.index" />
              <span class="passage" lang="en">{{ line.text }}</span>
            </label>
          </fieldset>
          <button type="button" class="btn-primary mt-4" :disabled="busy || !selection.length" @click="begin(chosen)">{{ t('Start copying') }}</button>
        </template>
        <template v-else-if="mode === 'copy' && current">
          <p class="mt-3" role="status">{{ t('Sentence {number} of {total}', { number: results.length + 1, total: round.length }) }}</p>
          <p class="passage prompt" lang="en" id="copy-source">{{ current.text }}</p>
          <form @submit.prevent="check">
            <label for="copy-answer" class="context">{{ t('Match the words, capitals and punctuation. Spacing and curly quotes are flexible.') }}</label>
            <textarea id="copy-answer" ref="input" v-model="draft" :readonly="busy" :maxlength="copyLimit" rows="4"
              lang="en" required class="input" :spellcheck="false" autocomplete="off" autocapitalize="none"
              autocorrect="off" aria-describedby="copy-source" @keydown="shortcut"></textarea>
            <div class="actions">
              <button class="btn-primary" type="submit" :disabled="busy || !draft.trim()">{{ t(results.length + 1 === round.length ? 'View results' : 'Next sentence') }}</button>
              <span class="context">Ctrl / ⌘ + Enter</span>
            </div>
          </form>
        </template>
        <template v-else-if="mode === 'results'">
          <h3 ref="report" tabindex="-1" class="mt-3 font-semibold">{{ t('Matching sentences: {count} / {total}', { count: results.length - missed.length, total: results.length }) }}</h3>
          <p v-if="retrying" class="context">{{ t('First attempt') }} · {{ firstCorrect }} / {{ chosen.length }}</p>
          <div class="actions mt-3">
            <button v-if="missed.length" type="button" class="btn-primary" :disabled="busy" @click="begin(missed, true)">{{ t('Retry missed sentences ({count})', { count: missed.length }) }}</button>
            <button type="button" class="btn-secondary" :disabled="busy" @click="choose">{{ t('Choose sentences') }}</button>
          </div>
          <ol class="mt-4">
            <li v-for="result in results" :key="result.line.index">
              <p class="context">{{ t('Sentence {number}', { number: result.line.index + 1 }) }} · {{ result.edits.length ? t('Changes: {count}', { count: result.edits.length }) : t('Exact match') }}</p>
              <p class="passage" lang="en">{{ result.line.text }}</p>
              <template v-if="result.edits.length">
                <p class="context">{{ t('You typed') }}: <span lang="en">{{ result.answer }}</span></p>
                <ul class="actions">
                  <li v-for="(edit, i) in result.edits" :key="i" class="edit">
                    <template v-if="!edit.typed">{{ t('Missing') }}: <strong lang="en">{{ edit.expected }}</strong></template>
                    <template v-else-if="!edit.expected">{{ t('Extra') }}: <s lang="en">{{ edit.typed }}</s></template>
                    <template v-else><s lang="en">{{ edit.typed }}</s> → <strong lang="en">{{ edit.expected }}</strong></template>
                  </li>
                </ul>
              </template>
            </li>
          </ol>
        </template>
      </template>
    </div>
  </dialog>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { useEventListener } from '@vueuse/core'
import { useI18n } from '@/i18n'
import { isCompositionKey } from '@/utils/practiceInput'
import { checkCopy, copyLimit, retryLines, storyLines, type CopyResult, type StoryLine } from '../utils/storyCopy'

const props = defineProps<{
  source: { index: number; title: string; text: string }
  isCurrent: () => Promise<boolean>
}>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const panel = ref<HTMLDialogElement>(), heading = ref<HTMLElement>(), report = ref<HTMLElement>(), input = ref<HTMLTextAreaElement>()
const lines = storyLines(props.source.text)
const selection = ref(lines.map(line => line.index))
const chosen = computed(() => lines.filter(line => selection.value.includes(line.index)))
const mode = ref<'choose' | 'copy' | 'results'>('choose')
const round = shallowRef<StoryLine[]>([]), results = shallowRef<CopyResult[]>([])
const missed = computed(() => retryLines(results.value))
const current = computed(() => round.value[results.value.length])
const firstCorrect = ref(0), retrying = ref(false), draft = ref('')
const ready = ref(false), busy = ref(false), stale = ref(false)

function focus(target: 'heading' | 'input' | 'report') {
  void nextTick(() => {
    if (!panel.value?.open) return
    panel.value.scrollTop = 0
    const element = target === 'heading' ? heading.value : target === 'input' ? input.value : report.value
    element?.focus()
  })
}
async function guarded(action: () => void) {
  if (busy.value || stale.value || !panel.value?.open) return
  busy.value = true
  try {
    const valid = await props.isCurrent().catch(() => false)
    if (!panel.value?.open) return
    if (!valid) {
      stale.value = true; draft.value = ''; results.value = []; round.value = []
      focus('heading')
      return
    }
    action()
  } finally { busy.value = false }
}
function begin(items: StoryLine[], retry = false) {
  if (!items.length) return
  void guarded(() => {
    retrying.value = retry
    round.value = items; results.value = []; draft.value = ''
    mode.value = 'copy'
    focus('input')
  })
}
function shortcut(event: KeyboardEvent) {
  if (event.key !== 'Enter' || (!event.metaKey && !event.ctrlKey) || isCompositionKey(event)) return
  event.preventDefault()
  check()
}
function check() {
  if (!draft.value.trim() || !current.value) return
  void guarded(() => {
    results.value = [...results.value, checkCopy(current.value, draft.value)]
    draft.value = ''
    if (current.value) focus('input')
    else {
      if (!retrying.value) firstCorrect.value = results.value.length - missed.value.length
      mode.value = 'results'
      focus('report')
    }
  })
}
function choose() {
  void guarded(() => {
    results.value = []; round.value = []
    mode.value = 'choose'
    focus('heading')
  })
}
onMounted(() => {
  panel.value?.showModal()
  void guarded(() => { ready.value = true; focus('heading') })
})
onBeforeUnmount(() => panel.value?.close())
useEventListener(window, 'focus', () => void guarded(() => {}))
</script>

<style scoped>
.story-copy {
  margin: auto; padding: 0; width: min(42rem, calc(100% - 2rem)); max-width: none; max-height: 88dvh;
  border-radius: var(--tb-radius); border: 1px solid var(--tb-border); color: var(--tb-text);
  background: var(--tb-panel); overflow: auto; overscroll-behavior: contain; overflow-wrap: anywhere;
}
.story-copy::backdrop { background: rgb(14 18 25 / .46); }
header, .actions { display: flex; align-items: center; flex-wrap: wrap; gap: .65rem; }
header { position: sticky; top: 0; z-index: 1; background: var(--tb-panel); justify-content: space-between; padding: .75rem 1.25rem; border-bottom: 1px solid var(--tb-border); }
h2 { font-weight: 600; font-size: 1.125rem; }
.copy-content { padding: 1.25rem; }
.context { color: var(--tb-muted); font-size: .875rem; }
button { min-height: 44px; }
fieldset { min-width: 0; margin-top: 1rem; }
fieldset label, ol > li { display: flex; padding-block: .75rem; gap: .75rem; border-bottom: 1px solid var(--tb-border); }
fieldset label { min-height: 44px; align-items: start; cursor: pointer; }
.story-copy fieldset input[type=checkbox] { min-height: 0; min-width: 0; width: 1.125rem; height: 1.125rem; margin-top: .35rem; flex-shrink: 0; accent-color: var(--tb-accent); }
.passage { font: 1.2rem/1.55 var(--tb-font-reading); white-space: pre-wrap; }
.prompt { padding: 1rem; margin-block: .75rem; border-inline-start: 3px solid var(--tb-accent); background: var(--tb-accent-soft); }
textarea.input { display: block; width: 100%; height: auto; margin-block: .65rem 1rem; font-size: 1.0625rem; line-height: 1.5; resize: vertical; }
ol > li { flex-direction: column; gap: .5rem; }
.edit { padding: .125rem .5rem; background: var(--tb-accent-soft); font-size: .9375rem; }
</style>
