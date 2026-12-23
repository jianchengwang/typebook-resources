<template>
  <section class="storybook-workspace app-workspace-frame" :aria-label="t('English storybooks')" :aria-busy="busy">
    <div class="library-bar">
      <slot v-if="embedded" name="back" />
      <RouterLink v-else-if="standalone" class="shelf-back" :to="{ name: shelf }"><span aria-hidden="true">‹</span> {{ t('Back to bookshelf') }}</RouterLink>
      <label v-if="!standalone" for="storybook-select">{{ t('Storybooks') }}</label>
      <select v-if="!standalone" id="storybook-select" :value="activeBookId" :disabled="busy || !books.length" @change="selectBook">
        <option v-if="!books.length" value="">{{ t('No storybooks yet') }}</option>
        <option v-for="(book, index) in books" :key="book.id" :value="book.id">{{ book.title.trim() || t('Untitled story {number}', { number: index + 1 }) }}</option>
      </select>
      <button v-if="!standalone" type="button" :disabled="busy || !loaded" @click="addBook">{{ t('New storybook') }}</button>
      <div ref="actionsTarget" class="story-actions"></div>
      <details v-if="activeBookId" class="book-options" ref="options">
        <summary :aria-label="t('Story options')" :title="t('Story options')">•••</summary>
        <div class="options-list" @click="options?.removeAttribute('open')">
          <div ref="toolsTarget"></div>
          <button type="button" class="delete-book" :disabled="busy" @click="removeBook">{{ t('Delete storybook') }}</button>
        </div>
      </details>
      <button v-if="!standalone" type="button" class="fullscreen-toggle" :title="t(fullscreen ? 'Exit Fullscreen' : 'Full Screen')" :aria-label="t(fullscreen ? 'Exit Fullscreen' : 'Full Screen')" :aria-pressed="fullscreen" @click="emit('fullscreenChange', !fullscreen)">
        <svg v-if="fullscreen" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3v6H3M15 3v6h6M3 15h6v6M21 15h-6v6" /></svg>
        <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5" /></svg>
      </button>
    </div>
    <p v-if="error" class="library-error" role="alert">{{ t(error) }} <button v-if="!loaded" type="button" @click="loadLibrary">{{ t('Try again') }}</button></p>
    <p v-if="!loaded && !error" class="library-status" role="status">{{ t('Loading storybooks…') }}</p>
    <p v-else-if="loaded && !activeBookId" class="library-status">{{ t(standalone ? 'Storybook not found.' : 'Create a storybook to get started.') }}</p>
    <StorybookEditor
      v-if="loaded && activeBookId"
      :key="activeBookId"
      ref="editor"
      :book-id="activeBookId"
      :start-reading="standalone && !embedded"
      :active="active && !busy"
      :image-generation-available="imageGenerationAvailable"
      :actions-target="actionsTarget"
      :tools-target="toolsTarget"
      :controls-disabled="busy || leaving"
      :inert="busy || leaving"
      @title-change="updateTitle(activeBookId, $event)"
    />
  </section>
</template>

<script setup lang="ts">
import "../theme.css"
import { onMounted, ref } from 'vue'
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useI18n } from '@/i18n'
import { useBookStore } from '../composables/useBookStore'
import { newStorybook } from '../utils/storybook'
import { activeStorybookKey, type StorybookSummary } from '../utils/storybookStorage'
import StorybookEditor from './StorybookEditor.vue'

const props = defineProps<{ active: boolean; imageGenerationAvailable: boolean; preferredBookId?: string; fullscreen?: boolean; standalone?: boolean; embedded?: boolean }>()
const emit = defineEmits<{ close: []; fullscreenChange: [fullscreen: boolean] }>()
const { t } = useI18n()
const router = useRouter()
const shelf=useRoute().params.slug?'storybooks':'companion-books'
const { records, storybookKey, deleteStorybook, listStorybooks, saveStorybook }=useBookStore()
const ownerId = records.ownerId()
const books = ref<StorybookSummary[]>([])
const activeBookId = ref('')
const editor = ref<{ prepareToLeave: () => Promise<void> } | null>(null)
const actionsTarget = ref<HTMLElement | null>(null)
const toolsTarget = ref<HTMLElement | null>(null)
const options = ref<HTMLDetailsElement | null>(null)
const busy = ref(false), loaded = ref(false), error = ref('')

// A standalone book is switched by the router, not the embedded selector.
// Keep the current editor (including its MP4 link) mounted on save failure.
const leaving = ref(false)
async function guardStoryExit() {
  if (!props.standalone || !activeBookId.value || !editor.value) return true
  if (leaving.value || busy.value) return false
  leaving.value = true
  try {
    await editor.value.prepareToLeave()
    return true
  } catch {
    try {
      await ElMessageBox.confirm(t('This story could not be saved. Leaving may lose your changes.'), t('Storybooks'), {
        confirmButtonText: t('Leave anyway'), cancelButtonText: t('Stay in editor'), type: 'warning', autofocus: false
      })
      return true
    } catch { return false }
  } finally { leaving.value = false }
}
defineExpose({ guardStoryExit })
onBeforeRouteLeave(guardStoryExit)
onBeforeRouteUpdate((to, from) => to.params.bookId === from.params.bookId || guardStoryExit())

function setActiveBook(id: string) {
  activeBookId.value = id
  records.settings.setItem(activeStorybookKey, id)
}
function updateTitle(id: string, title: string) {
  const item = books.value.find(book => book.id === id)
  if (item) item.title = title
}
async function createBook() {
  let id = crypto.randomUUID()
  while (books.value.some(book => book.id === id)) id = crypto.randomUUID()
  await saveStorybook(id, newStorybook(), ownerId)
  books.value.push({ id, title: '' })
  setActiveBook(id)
}
async function loadLibrary() {
  if (busy.value) return
  busy.value = true; error.value = ''
  try {
    if (props.standalone && props.preferredBookId) {
      const id = props.preferredBookId
      if ((await records.keys()).includes(storybookKey(id))) setActiveBook(id)
      loaded.value = true
      return
    }
    books.value = await listStorybooks()
    if (!books.value.length) {
      if (!props.standalone) await createBook()
    } else {
      const preferred = records.settings.getItem(activeStorybookKey) || props.preferredBookId
      setActiveBook(books.value.find(book => book.id === preferred)?.id ?? books.value[0].id)
    }
    loaded.value = true
  } catch { error.value = 'Could not load storybooks. Check browser storage and try again.' }
  finally { busy.value = false }
}
async function selectBook(event: Event) {
  const select = event.target as HTMLSelectElement, id = select.value
  if (busy.value || id === activeBookId.value || !books.value.some(book => book.id === id)) return
  busy.value = true; error.value = ''
  try { await editor.value?.prepareToLeave(); setActiveBook(id) }
  catch { select.value = activeBookId.value; error.value = 'Could not save the storybook. Check browser storage and try again.' }
  finally { busy.value = false }
}
async function addBook() {
  if (busy.value || !loaded.value) return
  busy.value = true; error.value = ''
  try { await editor.value?.prepareToLeave(); await createBook() }
  catch { error.value = 'Could not save the storybook. Check browser storage and try again.' }
  finally { busy.value = false }
}
async function removeBook() {
  if (busy.value || !activeBookId.value) return
  const id = activeBookId.value
  try { await ElMessageBox.confirm(t('Delete this storybook and all its pages?'), t('Delete storybook'), { confirmButtonText: t('Delete'), cancelButtonText: t('Cancel'), type: 'warning' }) } catch { return }
  if (busy.value || activeBookId.value !== id || !props.active) return
  busy.value = true; error.value = ''
  try {
    await editor.value?.prepareToLeave()
    await deleteStorybook(id, ownerId)
    if (props.embedded) { setActiveBook(''); emit('close'); return }
    if (props.standalone) { setActiveBook(''); await router.replace({name:shelf}); return }
    const index = books.value.findIndex(book => book.id === id)
    books.value = books.value.filter(book => book.id !== id)
    setActiveBook(books.value[Math.min(index, books.value.length - 1)]?.id || '')
  } catch { error.value = 'Could not remove the saved storybook. Check browser storage.' }
  finally { busy.value = false }
}
onMounted(loadLibrary)
</script>

<style scoped>
.storybook-workspace { container: storybook / inline-size; display: flex; flex: 1; flex-direction: column; min-width: 0; min-height: 0; background: var(--tb-bg); color: var(--tb-text); font-family: var(--tb-font-ui); }
.storybook-workspace :deep(:where(button, select, summary, input:not([hidden]))) {
  min-block-size: var(--story-target-size, 24px);
  min-inline-size: var(--story-target-size, 24px);
}
@media (pointer: coarse) {
  .storybook-workspace { --story-target-size: 44px; }
}
.library-bar {
  position: relative; z-index: 2; display: flex; align-items: center; flex-wrap: wrap;
  gap: .5rem; padding: .625rem 1rem; background: var(--tb-panel); border-bottom: 1px solid var(--tb-border);
}
.shelf-back { display: inline-flex; align-items: center; gap: .4rem; min-height: 2.25rem; color: var(--tb-accent); font-size: .875rem; }
.library-bar label { flex: none; font-size: .8125rem; font-weight: 500; }
.library-bar > :is(button, select), .options-list > button, .book-options summary {
  min-height: 2.25rem; padding: .375rem .75rem; border: 1px solid var(--tb-border);
  background: var(--tb-card); color: var(--tb-text); border-radius: var(--tb-radius);
  font-size: .8125rem; font-weight: 500;
}
.library-bar select { min-width: 0; flex: 1 1 120px; max-width: 340px; padding: .25rem 2rem .25rem .625rem; }
.library-bar > button, .options-list button { flex: none; white-space: nowrap; }
.library-bar :is(button, select, summary):hover:not(:disabled, [aria-pressed=true]) { background: var(--tb-hover); border-color: var(--tb-border-strong); }
.library-bar :is(button, select):disabled { opacity: .5; cursor: not-allowed; }
.library-bar button.delete-book, .library-error { color: var(--tb-danger); }
.library-bar button.fullscreen-toggle { display: grid; place-items: center; width: 2.25rem; height: 2.25rem; padding: 0; }
.fullscreen-toggle svg { width: 18px; height: 18px; }
.library-bar :is(button, select, a, summary):focus-visible { outline: 2px solid var(--tb-focus); outline-offset: 2px; }
.library-error, .library-status { margin: 14px 18px; font-size: 13px; }
.library-error button { text-decoration: underline; }
.library-status { color: var(--tb-muted); }
.story-actions { display: flex; flex: 1; flex-wrap: wrap; align-items: center; justify-content: center; gap: .5rem; }
.story-actions:empty { display: none; }
.book-options { position: relative; }
.book-options summary { display: grid; place-items: center; min-width: 2.5rem; cursor: pointer; list-style: none; }
.book-options summary::-webkit-details-marker { display: none; }
.options-list { position: absolute; top: 100%; right: 0; display: grid; gap: .25rem; min-width: 10rem; padding: .5rem; border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); background: var(--tb-panel); box-shadow: var(--tb-shadow-float); }
.options-list > div { display: grid; gap: .25rem; }
@container storybook (max-width: 590px) {
  .library-bar { padding: 8px 12px; }
  .library-bar select { max-width: none; }
  .story-actions { order: 2; flex-basis: 100%; }
  .book-options { margin-inline-start: auto; }
}
</style>
