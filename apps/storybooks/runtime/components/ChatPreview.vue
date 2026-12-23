<template>
        <div  class="story-preview">
          <div class="story-switch">
            <div class="html-views" role="group" :aria-label="t('Storybook')">
              <button type="button" :aria-pressed="!practising" @click="practising = false">{{ t('Read story') }}</button>
              <button type="button" :aria-pressed="practising" @click="practising = true">{{ t('Story practice') }}</button>
            </div>
            <button type="button" class="btn-secondary" :disabled="!page" @click="typing = true">{{ t('Type this page') }}</button>
          </div>
          <StorybookPractice v-if="page && (practising || visitedPractice)" v-show="practising" :text="page.text"
            :book-title="artifact.title" :page-index="pageIndex" :page-count="artifact.pages.length"
            :active="visible && practising && !typing" :owner-id="owner" @change-page="pageIndex = $event" />
          <template v-if="!practising">
            <article v-if="page" class="book-paper">
              <small>{{ artifact.title }} · {{ pageIndex + 1 }} / {{ artifact.pages.length }}</small>
              <p>{{ page.text }}</p>
              <p v-if="page.translationZh" class="translation">{{ page.translationZh }}</p>
            </article>
            <details v-if="page" class="illustration">
              <summary>{{ t('Illustration prompt') }}</summary>
              <p>{{ page.illustrationPrompt }}</p>
            </details>
            <div class="book-pager">
              <button class="btn-secondary" type="button" :disabled="!pageIndex" @click="pageIndex--">← {{ t('Previous page') }}</button>
              <button class="btn-secondary" type="button" :disabled="pageIndex >= artifact.pages.length - 1" @click="pageIndex++">{{ t('Next page') }} →</button>
            </div>
          </template>
          <p v-if="!practising && !savedBookId" class="muted">{{ t('Save the pages to your bookshelf. You can edit them and generate illustrations there.') }}</p>
        </div>
          <button  type="button" class="btn-primary" :disabled="busy" @click="saveBook">{{ t(savedBookId ? 'Edit & generate' : 'Save and edit storybook') }}</button>
    <CompanionTyping v-if="visible && typing && page" :text="page.text" :title="artifact.title"
      :source="t('Page {number}', { number: pageIndex + 1 })" back-label="Back to story" @close="typing = false" />
<p v-if="error" role="alert">{{ t(error) }}</p>
</template>
<script setup lang="ts">
import {ref,watch,computed,inject} from 'vue'
import {useRouter} from 'vue-router'
import {localProfileSnapshot} from '@/utils/localDatabase'
import {useI18n} from '@/i18n'
import {loadStorybook,saveStorybook} from '../utils/storybookStorage'
import {type ChatStory,toStorybook,openCompanionStory} from '../artifact'
import StorybookPractice from './StorybookPractice.vue'
import CompanionTyping from '@/components/study/CompanionTyping.vue'
const props=defineProps<{artifact:ChatStory}>()
const visible=defineModel<boolean>({required:true})
const {t}=useI18n()
const router=useRouter()
const owner=localProfileSnapshot().id
const showStory=inject(openCompanionStory,null)
const busy=ref(false),error=ref(''),pageIndex=ref(0)
const page=computed(()=>props.artifact.pages[pageIndex.value])
const practising = ref(false), visitedPractice = ref(false), typing = ref(false), savedBookId = ref('')
watch(practising, value => { if (value) visitedPractice.value = true })
async function saveBook() {
  if (props.artifact.type !== 'storybook' || busy.value) return
  const route = router.currentRoute.value
  busy.value = true
  try {
    let id = savedBookId.value
    if (!id || !await loadStorybook(id)) {
      id = crypto.randomUUID()
      await saveStorybook(id, toStorybook(props.artifact), owner)
      savedBookId.value = id
    }
    if (router.currentRoute.value === route && owner === localProfileSnapshot().id) {
      visible.value = false
      if (showStory) showStory(id)
      else await router.push({ name: 'companion-book', params: { bookId: id } })
    }
  } catch { error.value = 'Could not save the storybook. Check browser storage and try again.' }
  finally { busy.value = false }
}
</script>
<style scoped>
.html-views,.book-pager{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap}
.html-views button[aria-pressed=true]{background:var(--tb-accent);color:var(--tb-bg)}
.story-preview { display: grid; gap: .9rem; min-width: 0; }
.story-switch { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .5rem; }
.story-switch .html-views { gap: .25rem; }
.story-preview :deep(.study) { border-radius: .6rem; padding: 1rem; }
.story-preview :deep(.study .exercise), .story-preview :deep(.study .word-selection) { padding: 1rem; }
.book-paper { border-radius: 10px; background: #fcf7e9; color: #352f24; padding: clamp(1.25rem, 5vw, 3rem); overflow-wrap: anywhere; }
.book-paper small { opacity: .72; }
.book-paper p { margin-block: 1rem; font: 500 clamp(1.25rem, 2.6vw, 2rem)/1.65 Georgia, serif; white-space: pre-wrap; }
.book-paper .translation { font-size: 1rem; color: #635e4f; }
.illustration { font-size: .875rem; overflow-wrap: anywhere; }
.illustration summary { cursor: pointer; font-weight: 600; }
.illustration p { margin-top: .4rem; }
.book-pager { justify-content: space-between; }
</style>
