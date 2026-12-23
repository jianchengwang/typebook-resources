<template>
  <section class="study" :aria-label="t('Story practice')">
    <div class="study-shell">
      <div class="study-heading">
        <div>
          <p class="study-book">{{ bookTitle || t('Untitled story') }} · {{ t('Page {number} of {total}', { number: pageIndex + 1, total: pageCount }) }}</p>
          <h2>{{ t('Practice this page') }}</h2>
        </div>
        <div class="page-switch">
          <button type="button" class="study-button" :disabled="pageIndex === 0 || saving" @click="emit('changePage', pageIndex - 1)">{{ t('Previous page') }}</button>
          <button type="button" class="study-button" :disabled="pageIndex >= pageCount - 1 || saving" @click="emit('changePage', pageIndex + 1)">{{ t('Next page') }}</button>
        </div>
      </div>

      <div class="study-tabs" role="group" :aria-label="t('Practice type')">
        <button type="button" :class="{ selected: mode === 'dictation' }" :aria-pressed="mode === 'dictation'" :disabled="saving" @click="setMode('dictation')">{{ t('Listen and type') }}</button>
        <button type="button" :class="{ selected: mode === 'words' }" :aria-pressed="mode === 'words'" :disabled="saving" @click="setMode('words')">{{ t('Choose words') }}</button>
      </div>

      <p v-if="!sentences.length" class="empty">{{ t('Add English text to this page to start practicing.') }}</p>
      <template v-else>
        <div v-if="mode === 'words' && !wordPractice" class="word-selection">
          <h3>{{ t('Choose words from this page') }}</h3>
          <p>{{ t('Select words to practice or save to your collection.') }}</p>
          <div class="word-list" role="group" :aria-label="t('Words on this page')">
            <button v-for="word in words" :key="word" type="button" lang="en" :class="{ chosen: selectedWords.includes(word) }" :aria-pressed="selectedWords.includes(word)" :disabled="saving" @click="toggleWord(word)">{{ word }}</button>
          </div>
          <div class="selection-actions">
            <span>{{ t('{count} selected', { count: selectedWords.length }) }}</span>
            <button type="button" class="study-button" :disabled="!selectedWords.length || saving" @click="saveWords">{{ saving ? t('Saving…') : t('Save selected words') }}</button>
            <button type="button" ref="practiceSelection" class="study-button primary" :disabled="!selectedWords.length || saving" @click="startWordPractice">{{ t('Practice selected words') }}</button>
          </div>
          <p v-if="saveMessage" role="status" class="save-message">{{ t(saveMessage, { count: savedCount }) }}</p>
          <p v-if="saveError" role="alert" class="study-error">{{ t('Some words could not be saved. Retry to save the remaining words.') }}</p>
        </div>

        <div v-else-if="currentItem" class="exercise">
          <div class="exercise-top">
            <p>{{ mode === 'dictation' ? t('Sentence {number} of {total}', { number: itemIndex + 1, total: exerciseItems.length }) : t('Word {number} of {total}', { number: itemIndex + 1, total: exerciseItems.length }) }}</p>
            <button v-if="mode === 'words'" type="button" class="text-button" @click="endWordPractice">{{ t('Choose different words') }}</button>
          </div>
          <h3>{{ mode === 'dictation' ? t('Listen, then type the sentence') : t('Listen, then type the word') }}</h3>
          <button type="button" ref="listenButton" class="listen-button" @click="listen">{{ playback.isSpeaking.value ? t('Stop speaking') : t('Listen') }}</button>
          <p v-if="playback.status.value" class="audio-status" role="status">{{ t(playback.status.value) }}</p>
          <p v-if="playback.error.value" class="study-error" role="alert">{{ t(playback.error.value) }}</p>
          <label for="story-answer">{{ t('Your answer') }}</label>
          <p id="story-answer-hint" class="answer-hint">{{ t('Capitalization and punctuation do not affect the check.') }}</p>
          <textarea id="story-answer" ref="answerField" v-model="answer" rows="3" :readonly="checked" aria-describedby="story-answer-hint" :placeholder="t('Type what you hear…')" @keydown.enter="handleAnswerShortcut"></textarea>
          <div class="exercise-actions">
            <button type="button" class="study-button" :class="{ primary: !checked }" :disabled="!answer.trim()" @click="checked ? retryAnswer() : checkAnswer()">{{ t(checked ? 'Try again' : 'Check answer') }}</button>
            <button v-if="!checked" type="button" class="text-button" :aria-expanded="revealed" @click="revealed = !revealed">{{ t(revealed ? 'Hide answer' : 'Show answer') }}</button>
          </div>
          <div v-if="checked || revealed" class="answer-result" role="status">
            <p v-if="checked" :class="correct ? 'correct' : 'try-again'">{{ t(correct ? 'That matches!' : 'Compare your answer and try again.') }}</p>
            <p class="answer-label">{{ t('Story text') }}</p>
            <p class="answer-text" lang="en">{{ currentItem }}</p>
          </div>
          <div class="exercise-navigation">
            <button type="button" class="study-button" :disabled="itemIndex === 0" @click="changeItem(itemIndex - 1)">{{ t('Previous item') }}</button>
            <button type="button" class="study-button primary" :disabled="itemIndex >= exerciseItems.length - 1" @click="changeItem(itemIndex + 1)">{{ t('Next item') }}</button>
          </div>
        </div>
      </template>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { useI18n } from '@/i18n'
import { useReadAloud } from '@/platform/appModels'
import { learningCollectionsApi } from '@/utils/learningCollectionsApi'
import { isCompositionKey } from '@/utils/practiceInput'
import { storySentences, storyWords, studyAnswerMatches } from '../utils/storybookStudy'

const props = defineProps<{ text: string; bookTitle: string; pageIndex: number; pageCount: number; active: boolean; ownerId: string }>()
const emit = defineEmits<{ changePage: [index: number] }>()
const { t } = useI18n()
const playback = useReadAloud()
const listenButton = ref<HTMLButtonElement | null>(null)
const practiceSelection = ref<HTMLButtonElement | null>(null)
const answerField = ref<HTMLTextAreaElement | null>(null)
const mode = ref<'dictation' | 'words'>('dictation')
const wordPractice = ref(false), selectedWords = ref<string[]>([]), practiceWords = ref<string[]>([])
const itemIndex = ref(0), answer = ref(''), checked = ref(false), correct = ref(false), revealed = ref(false)
const saving = ref(false), saveError = ref(false), saveMessage = ref(''), savedCount = ref(0)
const sentences = computed(() => storySentences(props.text))
const words = computed(() => storyWords(props.text))
const exerciseItems = computed(() => mode.value === 'dictation' ? sentences.value : practiceWords.value)
const currentItem = computed(() => exerciseItems.value[itemIndex.value] || '')
let saveVersion = 0

function resetAnswer() { answer.value = ''; checked.value = false; correct.value = false; revealed.value = false }
function changeItem(index: number) {
  if (index < 0 || index >= exerciseItems.value.length) return
  void playback.stopSpeaking(); itemIndex.value = index; resetAnswer()
  void nextTick(() => listenButton.value?.focus())
}
function setMode(value: 'dictation' | 'words') {
  if (saving.value || mode.value === value) return
  void playback.stopSpeaking(); mode.value = value; wordPractice.value = false; itemIndex.value = 0; resetAnswer()
}
function toggleWord(word: string) {
  selectedWords.value = selectedWords.value.includes(word) ? selectedWords.value.filter(item => item !== word) : [...selectedWords.value, word]
  saveMessage.value = ''; saveError.value = false
}
function startWordPractice() {
  practiceWords.value = [...selectedWords.value]; wordPractice.value = true; itemIndex.value = 0; resetAnswer()
  void nextTick(() => listenButton.value?.focus())
}
function endWordPractice() {
  void playback.stopSpeaking(); wordPractice.value = false; itemIndex.value = 0; resetAnswer()
  void nextTick(() => practiceSelection.value?.focus())
}
function listen() { if (currentItem.value) void playback.toggleSpeak(currentItem.value) }
function checkAnswer() { if (!answer.value.trim() || !currentItem.value) return; correct.value = studyAnswerMatches(answer.value, currentItem.value); checked.value = true }
function handleAnswerShortcut(event: KeyboardEvent) {
  if (!(event.ctrlKey || event.metaKey) || isCompositionKey(event) || checked.value) return
  event.preventDefault()
  checkAnswer()
}
function retryAnswer() {
  checked.value = false; correct.value = false
  void nextTick(() => answerField.value?.focus())
}
async function saveWords() {
  if (!selectedWords.value.length || saving.value) return
  const version = ++saveVersion, context = props.text, title = props.bookTitle, selected = [...selectedWords.value]
  saving.value = true; saveError.value = false; saveMessage.value = ''; savedCount.value = 0
  try {
    for (const word of selected) {
      if (version !== saveVersion || !props.active) return
      const result = await learningCollectionsApi.save(props.ownerId, 'default', { text: word, kind: 'word', context, source: { title } })
      if (version !== saveVersion) return
      if (!result.duplicate) savedCount.value++
    }
    saveMessage.value = 'Saved {count} new words to Saved snippets. Existing words were kept.'
  } catch { if (version === saveVersion) saveError.value = true }
  finally { if (version === saveVersion) saving.value = false }
}
function resetPage() {
  void playback.stopSpeaking(); ++saveVersion; saving.value = false; selectedWords.value = []; practiceWords.value = []; wordPractice.value = false
  itemIndex.value = 0; saveError.value = false; saveMessage.value = ''; resetAnswer()
}
watch(() => [props.pageIndex, props.text], resetPage)
watch(() => props.active, active => { if (!active) { ++saveVersion; saving.value = false; void playback.stopSpeaking() } })
onUnmounted(() => { ++saveVersion; void playback.stopSpeaking() })
</script>

<style scoped>
.study { flex: 1; min-height: 0; overflow: auto; padding: clamp(1.25rem, 3vw, 2rem) clamp(1rem, 4vw, 3rem) 3rem; color: var(--tb-text); background: var(--tb-bg); }
.study-shell { max-width: 44rem; margin: 0 auto; }
.study-heading { display: flex; align-items: flex-end; justify-content: space-between; flex-wrap: wrap; gap: 1rem; }
.study-book { margin: 0 0 .375rem; color: var(--tb-muted); font-size: .8125rem; overflow-wrap: anywhere; }
.study-heading h2 { margin: 0; font: 600 1.375rem/1.25 var(--tb-font-ui); letter-spacing: -.01em; }
.page-switch, .selection-actions, .exercise-actions, .exercise-navigation { display: flex; align-items: center; flex-wrap: wrap; gap: .5rem; }
.study-button { min-height: 2.25rem; padding: .375rem .875rem; border: 1px solid var(--tb-border); border-radius: var(--tb-radius); color: var(--tb-text); background: var(--tb-card); font-size: .8125rem; font-weight: 500; white-space: nowrap; }
.study-button:hover:not(:disabled, .primary) { background: var(--tb-hover); border-color: var(--tb-border-strong); }
.study-button.primary { color: var(--tb-on-accent); background: var(--tb-accent); border-color: var(--tb-accent); }
.study :is(button, textarea):disabled { opacity: .5; cursor: not-allowed; }
.study :is(button, textarea):focus-visible { outline: 2px solid var(--tb-accent); outline-offset: 2px; }
.study-tabs { display: flex; width: fit-content; max-width: 100%; padding: 3px; gap: 2px; margin-top: 1.25rem; border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 2px); background: var(--tb-panel); }
.study-tabs button { flex: 1 1 auto; min-height: 2rem; padding: .375rem .875rem; border: 0; border-radius: var(--tb-radius); color: var(--tb-muted); font-size: .875rem; font-weight: 500; }
.study-tabs button.selected { color: var(--tb-accent); background: var(--tb-accent-soft); }
.exercise, .word-selection { margin-top: 1.25rem; padding: clamp(1.25rem, 3vw, 1.75rem); border: 1px solid var(--tb-border); border-radius: var(--card-radius); background: var(--tb-card); }
.exercise h3, .word-selection h3 { margin: 0 0 .75rem; font: 600 1.0625rem/1.4 var(--tb-font-ui); }
.exercise-top { display: flex; justify-content: space-between; gap: .75rem; margin-bottom: 1rem; color: var(--tb-muted); font-size: .8125rem; }
.word-selection > p, .empty, .answer-hint, .audio-status { color: var(--tb-muted); font-size: .875rem; line-height: 1.6; }
.word-list { display: flex; flex-wrap: wrap; gap: .5rem; margin: 1.125rem 0 1.375rem; }
.word-list button { max-inline-size: 100%; overflow-wrap: anywhere; min-height: 2.25rem; border: 1px solid var(--tb-border); border-radius: 999px; padding: .25rem .75rem; color: var(--tb-text); background: var(--tb-bg); font-size: .9375rem; }
.word-list button:hover { border-color: var(--tb-border-strong); }
.word-list button.chosen { background: var(--tb-accent-soft); border-color: var(--tb-accent); color: var(--tb-accent); }
.selection-actions { justify-content: flex-end; }
.selection-actions span { margin-right: auto; color: var(--tb-muted); font-size: .8125rem; }
.listen-button { margin: .25rem 0 1.25rem; min-height: 2.5rem; padding: .5rem 1rem; border: 0; border-radius: var(--tb-radius); color: var(--tb-accent); background: var(--tb-accent-soft); font-size: .875rem; font-weight: 500; }
.listen-button:hover { background: color-mix(in srgb, var(--tb-accent) 18%, var(--tb-panel)); }
.exercise label { display: block; margin-bottom: .5rem; font-size: .875rem; font-weight: 500; }
.exercise textarea { display: block; width: 100%; min-height: 6rem; padding: .75rem .875rem; border: 1px solid var(--tb-border); border-radius: var(--tb-radius); color: var(--tb-text); background: var(--tb-panel); font: 1.0625rem/1.6 var(--tb-font-reading); resize: vertical; }
.exercise textarea:focus-visible { border-color: var(--tb-accent); }
.exercise textarea[readonly] { background: var(--tb-hover); }
.answer-hint { margin: 0 0 .625rem; font-size: .8125rem; }
.exercise-actions { margin-top: .875rem; }
.text-button { min-height: 2.25rem; color: var(--tb-accent); font-size: .8125rem; font-weight: 500; text-decoration: underline; text-underline-offset: .2em; }
.answer-result { margin-top: 1.25rem; padding: .875rem 1rem; border-inline-start: 3px solid var(--tb-accent); border-radius: var(--tb-radius); background: var(--tb-hover); overflow-wrap: anywhere; }
.answer-result > p:first-child { margin-bottom: .5rem; font-size: .875rem; font-weight: 600; }
.answer-result .answer-label { color: var(--tb-muted); font-size: .75rem; }
.answer-result .answer-text { margin-top: .25rem; white-space: pre-wrap; font: 1.0625rem/1.6 var(--tb-font-reading); }
.exercise-navigation { justify-content: space-between; margin-top: 1.5rem; }
.save-message, .study-error { margin-top: .75rem; font-size: .8125rem; }
.study-error { color: var(--tb-danger); }
@container storybook (max-width: 520px) {
  .study { padding: 1.125rem .875rem 2rem; }
  .study-heading { align-items: start; }
  .page-switch { width: 100%; }
  .study-tabs { width: 100%; }
}
</style>
