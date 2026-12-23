<template>
  <section class="storybook" :aria-label="t('English storybook')">
    <Teleport v-if="actionsTarget" :to="actionsTarget">
      <button v-if="busy" type="button" class="story-button" :disabled="controlsDisabled" @click="translating ? cancelTranslation() : cancelGeneration()">{{ t('Stop generation') }}</button>
      <div v-if="book && !studying" class="mode-tabs" role="group" :aria-label="t('English storybook')">
        <button v-for="view in views" :key="view.id" type="button" :aria-pressed="currentView === view.id" :disabled="controlsDisabled || loading || busyKind === 'story'" @click="switchView(view.id)">{{ t(view.label) }}</button>
      </div>
      <button v-if="studying" type="button" class="story-button" @click="toggleStudy">{{ t('Back to story') }}</button>
    </Teleport>
    <Teleport v-if="toolsTarget && !studying" :to="toolsTarget">
      <button type="button" class="story-button" :disabled="controlsDisabled || !book || loading || busyKind === 'story'" @click="toggleStudy">{{ t('Story practice') }}</button>
      <button type="button" class="story-button" :disabled="controlsDisabled || !book || loading || !!pendingArt.size" @click="printStory">{{ t('Print story') }}</button>
    </Teleport>
    <p v-if="loading" class="story-notice" role="status">{{ t('Loading storybook…') }}</p>
    <div v-else-if="loadError" class="story-notice" role="alert">{{ t('The saved storybook could not be loaded. Your data has not been changed.') }} <button type="button" class="story-link" @click="loadBook">{{ t('Try again') }}</button></div>
    <div v-else-if="book && page && !studying" ref="layout" class="story-layout" :class="{ 'is-reading': reading, 'is-editor': !reading && !video }">
      <div class="story-main">
        <p v-if="pendingArt.size" class="story-notice" role="status">{{ t('Checking illustration…') }}</p>
        <p v-if="notice" class="story-notice" role="status">{{ t(notice) }}</p>
        <p v-if="saveError" class="story-error" role="alert">{{ t(saveError) }} <button type="button" class="story-link" @click="flushSave">{{ t('Retry') }}</button></p>
        <StorybookSubtitlePreview v-if="video && active" @review="reviewPage" :model-value="book.subtitleMode" @update:model-value="setLanguageMode('subtitleMode', $event)" :book="book" :page="page" :number="activeIndex + 1" :disabled="busy || !!pendingArt.size" />
        <div v-else-if="reading" class="story-spread">
          <Transition :name="turnDirection">
            <StorybookSpread :key="page.id" :model-value="book.readingMode" @update:model-value="setLanguageMode('readingMode', $event)" :page="page" :title="book.title" :number="activeIndex + 1" :total="book.pages.length" :portrait="orientation === 'portrait'" :parts="narrationParts" :current-part="currentPart" :paused="playback.isPaused.value" @edit="switchView('edit')" />
          </Transition>
        </div>
        <template v-else>
          <section class="book-tools" :aria-label="t('For the whole story')">
            <div class="book-title">
              <input v-model="book.title" maxlength="120" :disabled="busyKind === 'story'" :aria-label="t('Story title')" :placeholder="t('Your story title')" />
              <button v-if="reviewPages.length" class="story-button" @click="reviewPage(reviewPages[0] - 1)">{{ t('Review Chinese ({count})', { count: reviewPages.length }) }}</button>
              <button v-if="missing.length || !reviewPages.length" class="story-button primary" :disabled="busy || !textModel || !missing.length" @click="generate(missing.map(item => item.id))">{{ t(missing.length ? 'Generate missing Chinese ({count})' : 'No missing translations', { count: missing.length }) }}</button>
            </div>
            <p v-if="textModel" class="helper">{{ t('Generating sends the English text of each selected page to {model}.', { model: textModel.name + ' · ' + textModel.host }) }}</p>
            <p v-else class="feedback warn">{{ t('Choose a text model to generate Chinese, or enter a translation below.') }} <RouterLink to="/profile#ai-model">{{ t('Configure text model') }}</RouterLink></p>
            <div v-if="translating" class="feedback" role="status">{{ t('Translating page {current} of {total}…', { current: finished + 1, total }) }} <progress :value="finished" :max="total"></progress></div>
            <div v-else-if="total && !previewTarget" class="feedback" :class="{ warn: retryPages.length }" role="status">
              {{ t('Translations added: {count}.', { count: added }) }}
              <span v-if="translationStopped">{{ t('Translation stopped.') }}</span>
              <span v-if="skipped">{{ t('Pages edited during generation were skipped: {count}.', { count: skipped }) }}</span>
              <template v-if="retryPages.length">{{ t('Failed pages: {pages}.', { pages: failedNumbers }) }} <button class="story-link" :disabled="busy || !textModel" @click="generate(retryPages.map(item => item.id))">{{ t('Retry') }}</button></template>
            </div>
            <details class="illustration-settings cast" @toggle="openCast">
              <summary>{{ t('Story characters') }} · {{ book.characters?.length || 0 }}/8</summary>
              <p class="helper">{{ t('Add one photo per character. The first character leads the story. AI writing uses names and descriptions only.') }}</p>
              <p class="helper">{{ t('Photos stay in this browser and local backups. Illustration generation sends selected photos to your image provider after confirmation.') }}</p>
              <details class="character-prompt">
                <summary>{{ t('Cards keep the photo. How are characters drawn?') }}</summary>
                <p class="helper">{{ t(characterArtInstruction) }}</p>
              </details>
              <section class="library">
                <strong>{{ t('Character library') }} · {{ library.length }}</strong>
                <p class="helper">{{ t('Saved on this device. Changing or deleting a saved character leaves existing stories unchanged.') }}</p>
                <p v-if="libraryError" role="alert">{{ t('Could not access the character library. Check browser storage.') }}</p>
                <div v-for="saved in library" :key="saved.id" class="saved-person">
                  <img :src="saved.photo" alt="" />
                  <div><strong>{{ saved.name }}</strong><small>{{ saved.description }}</small></div>
                  <div class="creation-actions">
                    <button class="story-button" :disabled="busy || inBook(saved.id) || (book.characters?.length || 0) >= 8" @click="useCharacter(saved)">{{ inBook(saved.id) ? t('In this book') : t('Add to story') }}</button>
                    <button class="story-link danger" :disabled="libraryBusy || busy" @click="storeCharacter(saved, true)">{{ t('Delete from library') }}</button>
                  </div>
                </div>
              </section>
              <div v-for="(person, i) in book.characters" :key="person.id" class="person">
                <img :src="person.photo" :alt="person.name" />
                <div class="creation-block">
                  <input v-model="person.name" :disabled="busy" maxlength="60" :aria-label="t('Character name')" :placeholder="t('Character name')" />
                  <input v-model="person.description" :disabled="busy" maxlength="300" :aria-label="t('Character description')" :placeholder="t('Character description')" />
                  <div class="creation-actions">
                    <button v-if="i" class="story-link" :disabled="busy" @click="makeLead(i)">{{ t('Make protagonist') }}</button>
                    <strong v-else>{{ t('Protagonist') }}</strong>
                    <button class="story-link" :disabled="busy || libraryBusy || !person.name.trim() || libraryState(person) === 'saved'" @click="storeCharacter(person)">{{ libraryState(person) === 'saved' ? t('Saved to library') : libraryState(person) === 'changed' ? t('Update library') : t('Save to library') }}</button>
                    <button class="story-link danger" :disabled="busy" @click="removePerson(person.id)">{{ t('Remove character') }}</button>
                  </div>
                </div>
              </div>
              <input ref="photoInput" hidden type="file" accept="image/png,image/jpeg,image/webp,image/gif" @change="addPerson" />
              <button class="story-button" :disabled="busy || (book.characters?.length || 0) >= 8" @click="photoInput?.click()">{{ t('Add character photo') }}</button>
            </details>
            <div class="tool-columns">
            <details class="illustration-settings">
              <summary>{{ t('Start with an idea') }}</summary>
              <div class="creation-block">
                <label for="story-topic">{{ t('Start with an idea') }}</label>
                <textarea id="story-topic" v-model="book.idea" rows="3" :disabled="busy" :placeholder="t('A little fox finds a friend in the forest…')"></textarea>
                <label class="page-count">{{ t('Illustration composition') }}
                  <select v-model="orientation" :disabled="busy">
                    <option value="landscape">{{ t('Landscape') }}</option>
                    <option value="portrait">{{ t('Portrait (picture and text)') }}</option>
                  </select>
                </label>
                <p v-if="orientation === 'portrait'" class="helper">{{ t('Portrait uses a 4:5 illustration with the story text below.') }}</p>
                <div class="creation-actions">
                  <label class="page-count">{{ t('Pages') }} <select v-model.number="pageCount" :disabled="busy"><option :value="4">4</option><option :value="6">6</option><option :value="8">8</option></select></label>
                  <button type="button" class="story-button primary" :disabled="busy || !book.idea?.trim()" @click="generateStory">{{ busyKind === 'story' ? t('Writing story…') : t('Write with AI') }}</button>
                </div>
              </div>
            </details>
            <details class="illustration-settings" @toggle="openStyles">
              <summary>{{ t('Illustration settings') }}</summary>
              <div class="creation-block">
                <strong class="preset-title">{{ t('Style presets') }}</strong>
                <div class="preset-buttons">
                  <button v-for="(_, style) in artPresets" :key="style" type="button" class="story-button" :disabled="busy" :aria-pressed="book.artPreset === style" @click="book.artPreset = style">{{ t(style) }}</button>
                  <button type="button" class="story-button" :disabled="busy" :aria-pressed="!book.artPreset" @click="delete book.artPreset">{{ t('Custom style') }}</button>
                </div>
                <p v-if="book.artPreset" class="helper preset-preview">{{ t(artPresets[book.artPreset]) }}</p>
                <label>{{ t('Illustration style and characters') }} <small>{{ t('For the whole story') }}</small><textarea v-model="book.visualStyle" rows="3" maxlength="2000" :disabled="busy" :placeholder="t('Describe a consistent style and recurring characters…')"></textarea></label>
                <section class="my-styles">
                  <strong class="preset-title">{{ t('My styles') }}</strong>
                  <p class="helper">{{ t('Save this preset and text in this browser for other books. Photos are excluded.') }}</p>
                  <div class="style-save">
                    <input v-model="styleName" maxlength="60" :aria-label="t('Style name')" :placeholder="t('Style name')" :disabled="busy || stylesBusy" />
                    <button type="button" class="story-button" :disabled="busy || stylesBusy || !styleName.trim() || !(book.artPreset || book.visualStyle.trim())" @click="saveStyle">{{ matchingStyle ? t('Update style') : t('Save style') }}</button>
                  </div>
                  <p v-if="styleStatus" class="helper" role="status">{{ t(styleStatus) }}</p>
                  <div v-for="style in styles" :key="style.name" class="style-row">
                    <button type="button" class="story-button" :disabled="busy || stylesBusy" @click="applyStyle(style)">
                      <strong>{{ style.name }}</strong>
                      <small>{{ t(style.artPreset || 'Custom style') }} · {{ style.visualStyle || t('Style presets') }}</small>
                    </button>
                    <button type="button" class="story-link danger" :disabled="busy || stylesBusy" :aria-label="t('Delete style {name}', { name: style.name })" @click="deleteStyle(style)">{{ t('Delete') }}</button>
                  </div>
                </section>
              </div>
              <div class="batch-illustrations">
                <button type="button" class="story-button illustrate-all" :disabled="busy || !!pendingArt.size || !imageGenerationAvailable || !pagesNeedingIllustration.length" @click="illustrateMissing">{{ t('Batch generate illustrations') }}</button>
                <p v-if="imageGenerationAvailable && !busy" class="helper">{{ t('Adds illustrations to {count} pages without images that have text or a scene description. Existing images are kept.', { count: pagesNeedingIllustration.length }) }}</p>
                <p v-if="!imageGenerationAvailable" class="helper">{{ t('Configure an image model to generate illustrations.') }} <RouterLink to="/profile#image-model">{{ t('Configure image model') }}</RouterLink></p>
                <div v-if="busyKind === 'images'" class="batch-progress" role="status">
                  <span>{{ t('Illustrating {current} of {total}…', { current: imageProgress.current, total: imageProgress.total }) }}</span>
                  <progress :value="imageProgress.finished" :max="imageProgress.total" :aria-label="t('Illustration generation progress')"></progress>
                </div>
                <p v-else-if="busyKind === 'image'" class="helper" role="status">{{ t('Wait for this illustration to finish, or stop it before starting a batch.') }}</p>
                <button v-if="busyKind === 'image' || busyKind === 'images'" type="button" class="story-link stop-illustrations" @click="cancelGeneration">{{ t('Stop generation') }}</button>
                <div v-if="imageResult && !busy" class="batch-result" role="status">
                  <p v-if="imageResult.stopped">{{ t('Generation stopped. Illustrations kept: {count}.', { count: imageResult.generated }) }}</p>
                  <p v-else-if="imageResult.generated">{{ t('Illustrations generated: {count}.', { count: imageResult.generated }) }}</p>
                  <p v-else-if="!imageResult.failed">{{ t('No new illustrations were needed.') }}</p>
                  <p v-if="imageResult.failed">{{ t('Failed illustrations: {count}. Retry the missing pages.', { count: imageResult.failed }) }}</p>
                </div>
              </div>
            </details>
            </div>
          </section>
        <div class="editor-shell">
          <nav class="page-list" :aria-label="t('Story pages')">
            <button v-for="(item, index) in book.pages" :key="item.id" type="button" class="page-thumb" :aria-label="t('Page {number}', { number: index + 1 })" :aria-current="item.id === page.id ? 'page' : undefined" @click="selectPage(index)">
              <span class="thumb-image"><img v-if="item.image" :src="item.image" alt="" /></span>
              <span class="thumb-meta">{{ String(index + 1).padStart(2, '0') }}<span v-if="item.translationNeedsReview" class="review-mark" :title="t('Review translation')">!</span><i v-else-if="item.text.trim()" :class="{ missing: !item.translationZh?.trim() }"></i></span>
            </button>
            <button class="story-link" :disabled="busy || book.pages.length >= STORYBOOK_MAX_PAGES" @click="addPage">+ {{ t('Add page') }}</button>
          </nav>
          <div class="editor-main">
            <section class="editor-block">
              <div class="block-top"><strong>{{ t('Page {number}', { number: activeIndex + 1 }) }}</strong>
                <span v-if="page.translationNeedsReview" role="status">{{ t('English changed. Review the Chinese translation.') }}</span>
                <span v-else-if="page.text.trim()">{{ t(page.translationZh?.trim() ? 'Existing translation kept' : 'Chinese translation pending.') }}</span></div>
              <div class="field-grid">
                <label><span class="draft-heading">{{ t('English text for this page') }}<small>{{ englishDraft.length }} / 1200</small></span><textarea v-model="englishDraft" lang="en" rows="5" maxlength="1200" :disabled="busyKind === 'story'" :placeholder="t('Write the English story on this page…')"></textarea></label>
                <div><div class="field-label"><label for="story-zh">{{ t('Chinese translation (optional)') }}</label><button v-if="page.translationNeedsReview" class="story-link" :disabled="busy || !textModel || !page.text.trim() || suggestion?.page === page" @click="generate([], page)">{{ t('Preview new translation') }}</button>
                  <button v-else class="story-link" :disabled="busy || !textModel || !page.text.trim() || !!page.translationZh?.trim()" @click="generate([page.id])">{{ t('Translate this page') }}</button></div>
                  <textarea id="story-zh" v-model="chineseDraft" lang="zh-CN" rows="5" maxlength="1200" :disabled="busyKind === 'story'"></textarea></div>
              </div>
              <div v-if="page.translationNeedsReview" class="review-panel">
                <p v-if="previewFailed && previewTarget === page" class="feedback warn" role="alert">{{ t('Could not translate. Your draft is unchanged.') }}</p>
                <div v-if="suggestion?.page === page" class="feedback" role="status">
                  <strong>{{ t('Suggested translation') }}</strong>
                  <p lang="zh-CN">{{ suggestion.result }}</p>
                  <button class="story-button primary" :disabled="busy" @click="applySuggestion(page)">{{ t('Use suggestion') }}</button>
                  <button class="story-link" @click="discardSuggestion">{{ t('Dismiss') }}</button>
                </div>
                <div class="page-actions">
                  <span class="helper">{{ t('Until reviewed, this page uses English only in the reader and video.') }}</span>
                  <button v-if="suggestion?.page !== page" class="story-button primary" :disabled="busy || !page.text.trim() || !page.translationZh?.trim()" @click="acceptTranslation(page)">{{ t('Confirm current translation') }}</button>
                </div>
              </div>
            </section>
            <section class="editor-block page-art">
              <div class="story-art">
                <img v-if="page.image" :src="page.image" :alt="t('Illustration for page {number}', { number: activeIndex + 1 })" />
                <div v-else class="art-empty"><span aria-hidden="true">✧</span><p>{{ t('Your illustration goes here') }}</p></div>
                <p v-if="page.illustrationOrigin" class="helper art-origin">{{ t('Copied from {title} · Page {number}', { title: page.illustrationOrigin.title.trim() || t('Untitled story'), number: page.illustrationOrigin.number }) }}</p>
                <div v-if="!reading" class="art-actions">
                  <button type="button" :disabled="busy || !!pendingArt.size || !imageGenerationAvailable || !(page.text.trim() || page.illustrationPrompt.trim())" @click="illustratePage(page.id)">{{ busyKind === 'image' ? t('Illustrating…') : page.image ? t('Regenerate illustration') : t('Generate illustration') }}</button>
                  <button type="button" :disabled="busy" @click="galleryVisible = true">{{ t('My materials') }}</button>
                  <button type="button" :disabled="busy" @click="imageInput?.click()">{{ t('Upload image') }}</button>
                  <button v-if="page.image" type="button" :disabled="busy" @click="removeArt(page)">{{ t('Remove image') }}</button>
                  <input ref="imageInput" hidden type="file" accept="image/png,image/jpeg,image/webp,image/gif" @change="uploadImage" />
                </div>
              </div>
              <div class="illustration-fields">
                <div v-if="book.characters?.length" class="cast-picker">
                  <strong>{{ t('References for this page') }}</strong>
                  <p class="helper">{{ t('Auto matches names in the scene, or the page text if the scene is blank. Tick to override.') }}</p>
                  <label v-for="person in book.characters" :key="person.id">
                    <input type="checkbox" :disabled="busy" :checked="selectedIds.includes(person.id)" @change="togglePerson(person.id)" />
                    <img :src="person.photo" alt="" />{{ person.name }}
                  </label>
                  <button v-if="page.characterIds" class="story-link" :disabled="busy" @click="delete page.characterIds">{{ t('Restore automatic matching') }}</button>
                </div>
                <label>{{ t('This page’s scene') }} <small>{{ t('For this page only') }}</small><textarea v-model="page.illustrationPrompt" rows="6" maxlength="2000" :disabled="busy" :placeholder="t('Describe what happens in the picture…')"></textarea></label>
              </div>
              <button v-if="busyKind === 'image'" class="story-link" @click="cancelGeneration">{{ t('Stop generation') }}</button>
            </section>
            <div class="page-actions"><button type="button" class="story-link" :disabled="busy || activeIndex === 0" @click="movePage(-1)">{{ t('Move page earlier') }}</button><button type="button" class="story-link" :disabled="busy || activeIndex === book.pages.length - 1" @click="movePage(1)">{{ t('Move page later') }}</button><button type="button" class="story-link danger" :disabled="busy || book.pages.length === 1" @click="removePage">{{ t('Delete page') }}</button></div>
          </div>
        </div>
        </template>
        <div class="story-navigation">
          <div class="page-turns">
            <button type="button" :aria-label="t('Previous page')" :disabled="activeIndex === 0" @click="selectPage(activeIndex - 1)">‹</button>
            <span>{{ activeIndex + 1 }} / {{ book.pages.length }}</span>
            <button type="button" :aria-label="t('Next page')" :disabled="activeIndex >= book.pages.length - 1" @click="selectPage(activeIndex + 1)">›</button>
          </div>
          <button v-if="!video" type="button" class="story-button" aria-haspopup="dialog"
            :disabled="busy || controlsDisabled || !!pendingArt.size" @click="openCopy">{{ t('Type this page') }}</button>
          <div v-if="!video" class="play-controls">
            <button v-if="!playing" class="audio-play" :aria-label="playback.isSpeaking.value ? t('Stop speaking') : t('Listen to this page')" :title="playback.isSpeaking.value ? t('Stop speaking') : t('Listen to this page')" :disabled="!page.text.trim() || busyKind === 'story'" @click="readPage">{{ playback.isSpeaking.value ? '■' : '▶' }}</button>
            <span class="audio-label">{{ t('English narration') }}</span>
            <progress class="audio-progress" :aria-label="t('English narration')" :value="(playback.activeSentence.value?.index ?? -1) + 1" :max="playback.activeSentence.value?.total || 1"></progress>
            <button v-if="!playing" class="story-button" :disabled="busyKind === 'story' || !book.pages.some(item => item.text.trim())" @click="playStory">{{ t('Play from this page') }}</button>
            <template v-else><button class="story-button" @click="playback.togglePause()">{{ playback.isPaused.value ? t('Resume') : t('Pause') }}</button><button class="story-button" @click="stopPlayback">{{ t('Stop') }}</button></template>
          </div>
        </div>
        <p v-if="playback.error.value" class="story-error" role="alert">{{ t(playback.error.value) }}</p>
      </div>
    </div>
    <StoryCopy v-if="copySource && active" :source="copySource" :is-current="copyIsCurrent" @close="copySource = null" />
    <StorybookPractice
      v-if="book && page && !loading && !loadError && (studying || retainPractice)"
      v-show="studying"
      :text="page.text" :book-title="book.title" :page-index="activeIndex" :page-count="book.pages.length"
      :active="active && studying" :owner-id="ownerId" @change-page="selectPage"
    />
    <GalleryImagePicker v-model:visible="galleryVisible" destination="storybook" :story="{ bookId, ownerId }" @copy="copyAlbumImage" @confirm="chooseGalleryImage" />
  </section>
</template>

<script setup lang="ts">
import { ref, shallowReactive, computed, nextTick, watch, onMounted, onUnmounted, onDeactivated } from 'vue'
import { useEventListener } from '@vueuse/core'
import { ElMessageBox } from 'element-plus'
import { generateText, resolveImageProvider, generateImages, useReadAloud, narrationSynthesizer } from '@/platform/appModels'
import { useI18n } from '@/i18n'
import { useBookStore } from '../composables/useBookStore'
import { type SavedArtStyle } from '../utils/storybookStorage'
import { artPresets, characterArtInstruction, pageCharacters, type StoryCharacter } from '../utils/storybook'
import { readStoryArt } from '../utils/storyArt'
import type { GalleryImage } from '@/utils/localGallery'
import { publicErrorKey } from '@/utils/publicErrors'
import { storyNarrationParts } from '../utils/storybookStudy'
import { printPages } from '@/utils/printPages'
import { buildStorybookMessages, newStorybook, newStoryPage, parseStorybookResponse, storyIllustrationPrompt, STORYBOOK_MAX_PAGES, type IllustrationOrigin, type Storybook, type StoryPage } from '../utils/storybook'
import { StorybookConflict, storyPageSetting, type StorybookRevision } from '../utils/storybookStorage'
import GalleryImagePicker from './GalleryImagePicker.vue'
import StoryCopy from './StoryCopy.vue'
import StorybookPractice from './StorybookPractice.vue'
import StorybookSubtitlePreview from './StorybookSubtitlePreview.vue'
import StorybookSpread from './StorybookSpread.vue'
import { acceptTranslation, editEnglish, editChinese, reviewPageNumbers } from '../utils/storyTranslation'
import { useStoryTranslation } from '../composables/useStoryTranslation'

const props = defineProps<{ bookId: string; startReading?: boolean; active: boolean; imageGenerationAvailable: boolean; actionsTarget: HTMLElement | null; toolsTarget: HTMLElement | null; controlsDisabled: boolean }>()
const emit = defineEmits<{ titleChange: [title: string] }>()
const { t } = useI18n()
const { records, savedCharacters, writeCharacter, savedStyles, writeStyle, canCopyStory, isCurrentStorybook,
  loadStorybook, matchesAlbumPreview, saveStorybook } = useBookStore()
const ownerId = records.ownerId()
const book = ref<Storybook | null>(null)
const revision: StorybookRevision = { saved: null }
const conflictMessage = 'This story changed in another tab. Keep a copy of unsaved text and reload before editing.'
const { suggestion, previewTarget, previewFailed, applySuggestion, discardSuggestion, model: textModel, running: translating, finished, total, added, skipped, retryPages, stopped: translationStopped, missing, generate, cancel: cancelTranslation } = useStoryTranslation(book)
const failedNumbers = computed(() => retryPages.value.map(item => (book.value?.pages.indexOf(item) ?? -1) + 1).join(', '))
const orientation = computed({
  get: () => book.value?.orientation ?? 'landscape',
  set: (value: 'landscape' | 'portrait') => { if (book.value) book.value.orientation = value }
})
const loading = ref(true), loadError = ref(false), saveError = ref(''), notice = ref('')
const pageCount = ref(4), activeIndex = ref(0), reading = ref(false), studying = ref(false)
const turnDirection = ref('turn-forward')
watch(activeIndex, (index, previous) => { turnDirection.value = index < previous ? 'turn-back' : 'turn-forward' }, { flush: 'sync' })
const page = computed(() => book.value?.pages[activeIndex.value])
// Looking back at the page is not a new exercise. Keep one in-memory attempt
// only while the same page and English text remain in this book's editor.
const retainPractice = ref(false)
watch([page, () => page.value?.text], () => { retainPractice.value = false })
const englishDraft = computed({
  get: () => page.value?.text ?? '',
  set: (text: string) => { if (page.value) editEnglish(page.value, text) }
})
const chineseDraft = computed({
  get: () => page.value?.translationZh ?? '',
  set: (text: string) => { if (page.value) editChinese(page.value, text) }
})
const reviewPages = computed(() => reviewPageNumbers(book.value?.pages ?? []))
async function reviewPage(index: number) {
  selectPage(index)
  switchView('edit')
  await nextTick()
  layout.value?.querySelector<HTMLTextAreaElement>('#story-zh')?.focus()
}
const pagesNeedingIllustration = computed(() => book.value?.pages.filter(item => !item.image && (item.text.trim() || item.illustrationPrompt.trim())) ?? [])
const busyKind = ref<'photo' | 'story' | 'image' | 'images' | ''>('')
const busy = computed(() => !!busyKind.value || translating.value)
const imageProgress = ref({ current: 0, total: 0, finished: 0, generated: 0, failed: 0 })
const imageResult = ref<{ generated: number; failed: number; stopped: boolean } | null>(null)
const pendingArt = shallowReactive(new Map<string, AbortController>())
const galleryVisible = ref(false), imageInput = ref<HTMLInputElement | null>(null)
const video = ref(false)
const views = [{ id: 'read', label: 'Read story' }, { id: 'edit', label: 'Edit & generate' }, { id: 'video', label: 'Video subtitles' }] as const
const currentView = computed(() => video.value ? 'video' : reading.value ? 'read' : 'edit')
const playback = useReadAloud({ preserveLineBreaks: true, speech: narrationSynthesizer })
const layout = ref<HTMLElement | null>(null)
const sourceChangedMessage = 'The source changed or is unavailable. Reopen the album and choose again.'
watch([notice, saveError], ([message, error]) => {
  if (layout.value && (message === conflictMessage || error === conflictMessage || message === sourceChangedMessage)) {
    layout.value.scrollTop = 0
  }
}, { flush: 'post' })
const narrationParts = computed(() => storyNarrationParts(page.value?.text || ''))
const currentPart = computed(() => {
  const chunk = playback.activeSentence.value
  if (!chunk || playback.playbackSource.value !== page.value?.text) return -1
  return narrationParts.value.findIndex(part => part.firstChunk <= chunk.index && chunk.index <= part.lastChunk)
})
watch([currentPart, () => page.value?.id], () => {
  const pane = layout.value
  const sentence = pane?.querySelector('.current-sentence')
  if (!pane || !sentence || !reading.value) return
  const bounds = pane.getBoundingClientRect(), line = sentence.getBoundingClientRect()
  if (line.top < bounds.top || line.bottom > bounds.bottom) pane.scrollTop += line.top - bounds.top - 16
}, { flush: 'post' })
const playing = ref(false)
let playVersion = 0, loadVersion = 0, dirty = false
let controller: AbortController | null = null
let saveTimer: ReturnType<typeof setTimeout> | null = null
let pendingSave: Promise<void> = Promise.resolve()
let saving = false, saveVersion = 0
type ModeField = 'readingMode' | 'subtitleMode'
const pendingModes = new Map<ModeField, string>()
const modeSetting = (field: ModeField) => `pending:${ownerId}:${props.bookId}:${field}`

function setLanguageMode(field: ModeField, mode: Storybook[ModeField]) {
  if (!book.value || !mode || book.value[field] === mode) return
  const change = `${mode}:${crypto.randomUUID()}`
  records.settings.setItem(modeSetting(field), change)
  pendingModes.set(field, change)
  book.value[field] = mode
  void flushSave()
}

async function loadBook() {
  const version = ++loadVersion
  loading.value = true; loadError.value = false
  try {
    const saved = await loadStorybook(props.bookId)
    if (version !== loadVersion) return
    revision.saved = saved
    book.value = saved ? structuredClone(saved) : newStorybook()
    if (saved) for (const field of ['readingMode', 'subtitleMode'] as const) {
      const change = records.settings.getItem(modeSetting(field))
      const mode = change?.split(':')[0]
      if (change && (mode === 'english' || mode === 'bilingual')) {
        book.value[field] = mode
        pendingModes.set(field, change)
        dirty = true
      }
    }
    const savedPage = records.settings.getItem(storyPageSetting(props.bookId))
    activeIndex.value = Math.max(0, book.value.pages.findIndex(item => item.id === savedPage))
    reading.value = !!props.startReading && book.value.pages.some(item => item.text.trim() || item.image)
  } catch { if (version === loadVersion) loadError.value = true }
  finally { if (version === loadVersion) loading.value = false }
  if (version === loadVersion && pendingModes.size) void flushSave()
}
function flushSave(): Promise<void> {
  if (saveTimer) { clearTimeout(saveTimer); saveTimer = null }
  if (!dirty || !book.value || loading.value || loadError.value) return pendingSave
  dirty = false
  const version = ++saveVersion
  saving = true
  const modes = new Map(pendingModes)
  pendingSave = saveStorybook(props.bookId, book.value, ownerId, revision).then(() => {
    for (const [field, change] of modes) {
      if (records.settings.getItem(modeSetting(field)) === change) records.settings.removeItem(modeSetting(field))
      if (pendingModes.get(field) === change) pendingModes.delete(field)
    }
    if (version === saveVersion) saveError.value = ''
  }).catch(error => {
    if (version === saveVersion) {
      dirty = true
      saveError.value = error instanceof StorybookConflict ? conflictMessage : 'Could not save the storybook. Check browser storage and try again.'
    }
    throw error
  }).finally(() => { if (version === saveVersion) saving = false })
  // UI callbacks do not await saves; backups still receive the rejected promise.
  void pendingSave.catch(() => {})
  return pendingSave
}
const unregisterFlusher = records.registerLocalDataFlusher(flushSave)
watch(() => page.value?.id, id => {
  galleryVisible.value = false
  if (id) records.settings.setItem(storyPageSetting(props.bookId), id)
})
watch(() => book.value?.title, title => { if (title !== undefined) emit('titleChange', title) })
watch(book, () => {
  if (loading.value || loadError.value || !book.value) return
  dirty = true
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => { void flushSave() }, 450)
}, { deep: true, flush: 'sync' })
// Browser reload/close cannot await IndexedDB like an in-app route can.
useEventListener(window, 'beforeunload', (event: BeforeUnloadEvent) => {
  if (!dirty && !saving) return
  event.preventDefault()
  event.returnValue = true
})
useEventListener(window, 'pagehide', () => { void flushSave() })
useEventListener(document, 'visibilitychange', () => { if (document.hidden) void flushSave() })
onMounted(loadBook)
function stopPlayback() { ++playVersion; playing.value = false; void playback.stopSpeaking() }
function cancelGeneration() {
  if (busyKind.value === 'images') imageResult.value = { generated: imageProgress.value.generated, failed: imageProgress.value.failed, stopped: true }
  else notice.value = 'Generation stopped. Completed pages are kept.'
  controller?.abort(); controller = null; busyKind.value = ''
}
function stopWork(save = true) {
  for (const id of pendingArt.keys()) cancelArt(id)
  cancelTranslation()
  if (controller) cancelGeneration()
  busyKind.value = ''
  stopPlayback()
  if (save) void flushSave()
  galleryVisible.value = false
}
function prepareToLeave(): Promise<void> { stopWork(); return flushSave() }
defineExpose({ prepareToLeave })
onDeactivated(stopWork)
onUnmounted(() => {
  ++loadVersion
  // Do not silently repeat a failed write after the user has chosen to leave.
  // A fresh, debounced edit still gets its normal final flush.
  stopWork(!saveError.value || !!saveTimer)
  unregisterFlusher()
})
watch(() => props.active, active => { if (!active) stopWork() })
function selectPage(index: number) {
  if (!book.value || index < 0 || index >= book.value.pages.length) return
  stopPlayback(); activeIndex.value = index
  if (layout.value) layout.value.scrollTop = 0
}
function addPage() {
  if (!book.value || book.value.pages.length >= STORYBOOK_MAX_PAGES) return
  book.value.pages.push(newStoryPage()); selectPage(book.value.pages.length - 1)
}
async function removePage() {
  if (!book.value || book.value.pages.length <= 1 || !page.value) return
  const id = page.value.id
  try { await ElMessageBox.confirm(t('Delete this story page?'), t('Delete page'), { confirmButtonText: t('Delete'), cancelButtonText: t('Cancel'), type: 'warning' }) } catch { return }
  if (!props.active || busy.value || !book.value) return
  const index = book.value.pages.findIndex(item => item.id === id)
  if (index < 0 || book.value.pages.length <= 1) return
  cancelArt(id); stopPlayback(); book.value.pages.splice(index, 1); activeIndex.value = Math.min(index, book.value.pages.length - 1)
}
function movePage(delta: number) {
  if (!book.value) return
  const next = activeIndex.value + delta
  if (next < 0 || next >= book.value.pages.length) return
  stopPlayback()
  const [item] = book.value.pages.splice(activeIndex.value, 1)
  book.value.pages.splice(next, 0, item); activeIndex.value = next
}
function switchView(view: typeof views[number]['id']) {
  stopPlayback()
  void flushSave()
  reading.value = view === 'read'
  video.value = view === 'video'
  if (layout.value) layout.value.scrollTop = 0
}
const copySource = ref<{ pageId: string; index: number; title: string; text: string } | null>(null)
function openCopy() {
  if (!book.value || !page.value || busy.value || !props.active || studying.value) return
  stopPlayback()
  copySource.value = { pageId: page.value.id, index: activeIndex.value, text: page.value.text, title: book.value.title }
}
async function copyIsCurrent() {
  const source = copySource.value
  if (!source || !await canCopyStory(ownerId, props.bookId, revision)) return false
  return props.active && source === copySource.value && source.index === activeIndex.value &&
    source.pageId === page.value?.id && source.text === page.value.text && source.title === book.value?.title
}
watch(() => props.active, active => { if (!active) copySource.value = null })
function toggleStudy() {
  stopPlayback()
  retainPractice.value = studying.value
  studying.value = !studying.value
}
async function readPage() {
  if (!page.value?.text) return
  reading.value = true
  await playback.toggleSpeak(page.value.text)
}
async function playStory() {
  if (!book.value || playing.value) return
  const version = ++playVersion
  reading.value = true
  playing.value = true
  if (playback.isSpeaking.value) await playback.stopSpeaking()
  if (version !== playVersion) return
  for (let index = activeIndex.value; index < book.value.pages.length && version === playVersion; index++) {
    activeIndex.value = index
    const text = book.value.pages[index].text
    if (!text.trim()) continue
    await playback.toggleSpeak(text)
    if (playback.error.value || playback.isPlaybackActive.value) break
  }
  if (version === playVersion) playing.value = false
}
const styles = ref<SavedArtStyle[]>([])
const stylesBusy = ref(false)
const styleName = ref('')
const styleStatus = ref('')
const matchingStyle = computed(() => styles.value.find(item => item.name === styleName.value.trim()))
function openStyles(event: Event) {
  if ((event.target as HTMLDetailsElement).open && !stylesBusy.value) void refreshStyles()
}
async function refreshStyles(style?: SavedArtStyle, remove = false) {
  stylesBusy.value = true
  styleStatus.value = ''
  try {
    if (style) await writeStyle(ownerId, style, remove)
    styles.value = await savedStyles(ownerId)
    if (style) styleStatus.value = remove ? 'Style deleted.' : 'Style saved.'
  } catch {
    styleStatus.value = 'Could not access your styles. Check browser storage.'
  } finally { stylesBusy.value = false }
}
function saveStyle() {
  if (!book.value || stylesBusy.value || busy.value) return
  const name = styleName.value.trim()
  if (matchingStyle.value && !window.confirm(t('Update saved style {name}?', { name }))) return
  const { artPreset, visualStyle } = book.value
  void refreshStyles({ name, artPreset, visualStyle })
}
function applyStyle(style: SavedArtStyle) {
  const current = book.value
  if (!current || stylesBusy.value || busy.value) return
  if (current.visualStyle.trim() && current.visualStyle !== style.visualStyle &&
      !window.confirm(t('Replace the current style text with {name}?', { name: style.name }))) return
  current.visualStyle = style.visualStyle
  current.artPreset = style.artPreset
  styleName.value = style.name
  styleStatus.value = 'Style applied.'
}
function deleteStyle(style: SavedArtStyle) {
  if (!window.confirm(t('Delete style {name}? Existing books keep their styles.', { name: style.name }))) return
  if (matchingStyle.value?.name === style.name) styleName.value = ''
  void refreshStyles(style, true)
}

const library = ref<StoryCharacter[]>([])
const libraryBusy = ref(false)
const libraryError = ref(false)
const inBook = (id: string) => book.value?.characters?.some(person => person.id === id)
function libraryState(person: StoryCharacter) {
  const saved = library.value.find(item => item.id === person.id)
  if (!saved) return 'new'
  return saved.name === person.name && saved.description === person.description && saved.photo === person.photo ? 'saved' : 'changed'
}
async function openCast(event: Event) {
  if (!(event.target as HTMLDetailsElement).open || libraryBusy.value) return
  await refreshLibrary()
}
async function refreshLibrary(person?: StoryCharacter, remove = false) {
  libraryBusy.value = true
  libraryError.value = false
  try {
    if (person) await writeCharacter(ownerId, person, remove)
    library.value = await savedCharacters(ownerId)
  } catch {
    libraryError.value = true
  } finally { libraryBusy.value = false }
}
async function storeCharacter(person: StoryCharacter, remove = false) {
  if (libraryBusy.value || busy.value) return
  if (remove && !window.confirm(t('Delete {name} from the library? Existing stories keep their copies.', { name: person.name }))) return
  await refreshLibrary(person, remove)
}
function useCharacter(person: StoryCharacter) {
  const current = book.value
  if (!current || busy.value || inBook(person.id) || (current.characters?.length || 0) >= 8) return
  current.characters ??= []
  const { id, name, description, photo } = person
  current.characters.push({ id, name, description, photo })
}
const photoInput = ref<HTMLInputElement>()
const selectedIds = computed(() => book.value && page.value ? pageCharacters(book.value, page.value).map(person => person.id) : [])
function togglePerson(id: string) {
  const ids = selectedIds.value
  if (page.value) page.value.characterIds = ids.includes(id) ? ids.filter(item => item !== id) : [...ids, id]
}
function makeLead(index: number) {
  const cast = book.value?.characters
  if (cast) cast.unshift(...cast.splice(index, 1))
}
function removePerson(id: string) {
  const current = book.value
  if (!current) return
  current.characters = current.characters?.filter(person => person.id !== id)
  for (const item of current.pages) {
    if (item.characterIds) item.characterIds = item.characterIds.filter(value => value !== id)
  }
}
async function addPerson(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const current = book.value
  if (!file || !current || busy.value || (current.characters?.length || 0) >= 8) return
  const request = controller = new AbortController()
  busyKind.value = 'photo'
  notice.value = ''
  try {
    const img = new Image()
    img.src = await readStoryArt(file, request.signal)
    await img.decode()
    if (request.signal.aborted || current !== book.value || !props.active) return
    // Re-encode for bounded payloads and discard camera metadata.
    const scale = Math.min(1, 1024 / Math.max(img.naturalWidth, img.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale))
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale))
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = 'white'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    const photo = canvas.toDataURL('image/jpeg', 0.88)
    if (!photo.startsWith('data:image/jpeg;')) throw new Error()
    current.characters ??= []
    current.characters.push({ id: crypto.randomUUID(), name: '', description: '', photo })
  } catch {
    if (!request.signal.aborted) notice.value = 'Use a valid PNG, JPEG, WebP or GIF image up to 20 MB.'
  } finally {
    if (controller === request) { controller = null; busyKind.value = '' }
  }
}
function validNames(current: Storybook) {
  const names = current.characters?.map(person => person.name.trim().toLowerCase()) || []
  if (!names.includes('') && new Set(names).size === names.length) return true
  notice.value = 'Give each character a unique name.'
  return false
}
// Bind consent to this operation, destination and per-page reference order.
const approvals = new WeakMap<AbortController, { endpoint: string; pages: Map<string, string[]> }>()
function approvePhotos(request: AbortController, current: Storybook, pages: StoryPage[]) {
  if (!validNames(current)) return false
  const names = new Set(pages.flatMap(item => pageCharacters(current, item).map(person => person.name)))
  if (!names.size) return true
  const provider = resolveImageProvider()
  if (!provider || provider.protocol === 'images') {
    notice.value = 'Choose an image model with reference support via OpenRouter or Chat Completions.'
    return false
  }
  const endpoint = provider.endpoint
  if (!endpoint || !window.confirm(t('Send reference photos of {names} to {host} for illustration?', {
    names: [...names].join(', '), host: new URL(endpoint).host
  }))) return false
  approvals.set(request, {
    endpoint,
    pages: new Map(pages.map(item => [item.id, pageCharacters(current, item).map(person => person.id)]))
  })
  return true
}
async function generateStory() {
  if (!book.value || busy.value || !book.value.idea?.trim()) return
  if (!validNames(book.value)) return
  const idea = book.value.idea
  if (book.value.title || book.value.pages.some(item => item.text || item.translationZh || item.image || item.illustrationPrompt)) {
    try { await ElMessageBox.confirm(t('Replace the current story and its pages?'), t('Write with AI'), { confirmButtonText: t('Replace story'), cancelButtonText: t('Cancel'), type: 'warning' }) } catch { return }
  }
  if (!props.active || busy.value) return
  stopPlayback()
  const request = controller = new AbortController()
  busyKind.value = 'story'; notice.value = ''; imageResult.value = null
  try {
    const response = await generateText({ messages: buildStorybookMessages(idea, pageCount.value, orientation.value, book.value.characters), signal: request.signal })
    if (request.signal.aborted || controller !== request) return
    const generated = parseStorybookResponse(response, pageCount.value)
    const { characters, artPreset, visualStyle, readingMode, subtitleMode } = book.value
    book.value = {
      ...generated, characters, artPreset, idea, orientation: orientation.value, readingMode, subtitleMode,
      visualStyle: visualStyle.trim() || artPreset ? visualStyle : generated.visualStyle
    }
    activeIndex.value = 0
  } catch (error) { if (!request.signal.aborted) notice.value = publicErrorKey(error, 'Could not create the story. Check your AI settings and try again.') }
  finally { if (controller === request) { controller = null; busyKind.value = '' } }
}
async function generateForPage(id: string, request: AbortController, onlyIfMissing = false): Promise<boolean> {
  const currentBook = book.value
  const target = currentBook?.pages.find(item => item.id === id)
  if (!currentBook || !target || (onlyIfMissing && (target.image || !(target.text.trim() || target.illustrationPrompt.trim())))) return false
  const people = currentBook.characters?.length ? pageCharacters(currentBook, target) : []
  if (people.length) {
    const consent = approvals.get(request)
    const ids = consent?.pages.get(id)
    if (!ids || ids.length !== people.length || people.some((person, i) => person.id !== ids[i]) ||
        consent?.endpoint !== resolveImageProvider()?.endpoint) {
      throw new Error('Reference selection or provider changed.')
    }
  }
  const result = await generateImages({
    prompt: storyIllustrationPrompt(currentBook, target),
    images: people.map(person => ({ url: person.photo })),
    portrait: currentBook.orientation === 'portrait', source: 'embedded', signal: request.signal })
  if (request.signal.aborted || controller !== request || book.value !== currentBook || (onlyIfMissing && target.image)) return false
  const image = await readStoryArt(result.images[0], request.signal)
  if (request.signal.aborted || controller !== request || book.value !== currentBook || (onlyIfMissing && target.image)) return false
  delete target.illustrationOrigin
  target.image = image
  return true
}
async function illustratePage(id: string) {
  if (busy.value || !props.imageGenerationAvailable) return
  const request = new AbortController()
  if (book.value?.characters?.length && !approvePhotos(request, book.value, book.value.pages.filter(item => item.id === id))) return
  controller = request; busyKind.value = 'image'; notice.value = ''; imageResult.value = null
  try { await generateForPage(id, request) }
  catch (error) { if (!request.signal.aborted) notice.value = publicErrorKey(error, 'Could not generate the illustration. Check your image model and try again.') }
  finally { if (controller === request) { controller = null; busyKind.value = '' } }
}
async function illustrateMissing() {
  if (!book.value || busy.value || !props.imageGenerationAvailable) return
  const ids = pagesNeedingIllustration.value.map(item => item.id)
  if (!ids.length) return
  const request = new AbortController()
  if (book.value.characters?.length && !approvePhotos(request, book.value, pagesNeedingIllustration.value)) return
  controller = request; busyKind.value = 'images'; notice.value = ''; imageResult.value = null
  imageProgress.value = { current: 0, total: ids.length, finished: 0, generated: 0, failed: 0 }
  try {
    for (let index = 0; index < ids.length && !request.signal.aborted; index++) {
      imageProgress.value.current = index + 1
      try {
        const generated = await generateForPage(ids[index], request, true)
        if (generated && !request.signal.aborted && controller === request) imageProgress.value.generated++
      } catch {
        if (!request.signal.aborted && controller === request) imageProgress.value.failed++
      }
      if (request.signal.aborted || controller !== request) return
      imageProgress.value.finished++
    }
    imageResult.value = { generated: imageProgress.value.generated, failed: imageProgress.value.failed, stopped: false }
  } finally { if (controller === request) { controller = null; busyKind.value = '' } }
}
function cancelArt(id: string) {
  pendingArt.get(id)?.abort()
  pendingArt.delete(id)
}
function removeArt(target: StoryPage) {
  cancelArt(target.id)
  delete target.illustrationOrigin
  target.image = ''
}
async function replaceArt(target: StoryPage, source: File | string, origin?: IllustrationOrigin) {
  if (!props.active || busy.value) return
  const current = book.value
  const request = new AbortController()
  cancelArt(target.id)
  pendingArt.set(target.id, request)
  notice.value = ''
  const valid = () => props.active && pendingArt.get(target.id) === request &&
    book.value === current && current?.pages.includes(target)
  try {
    const data = await readStoryArt(source, request.signal)
    if (!valid()) return
    if (origin) {
      const matches = await matchesAlbumPreview(ownerId, origin, data).catch(() => false)
      if (!valid()) return
      if (!matches) {
        notice.value = sourceChangedMessage
        return
      }
      // Avoid showing a successful copy in an outdated editor. The write
      // transaction also checks for edits made during the autosave delay.
      const currentDestination = await isCurrentStorybook(props.bookId, revision).catch(() => false)
      if (!valid()) return
      if (!currentDestination) { notice.value = conflictMessage; return }
    }
    if (origin) target.illustrationOrigin = origin
    else delete target.illustrationOrigin
    target.image = data
  } catch (error) {
    if (valid()) notice.value = error instanceof Error && error.message === 'Use a valid PNG, JPEG, WebP or GIF image up to 20 MB.'
      ? error.message : 'Could not load the selected image.'
  } finally {
    if (pendingArt.get(target.id) === request) pendingArt.delete(target.id)
  }
}
function copyAlbumImage(origin: IllustrationOrigin, image: string, selectedOwner: string) {
  if (!galleryVisible.value || selectedOwner !== ownerId || !page.value || origin.bookId === props.bookId) return
  galleryVisible.value = false
  void replaceArt(page.value, image, origin)
}
function chooseGalleryImage(images: GalleryImage[], selectedOwner: string) {
  if (selectedOwner !== ownerId || !page.value || !images[0]) return
  galleryVisible.value = false
  void replaceArt(page.value, images[0].dataUrl)
}
function uploadImage(event: Event) {
  const input = event.target as HTMLInputElement, file = input.files?.[0]
  input.value = ''
  if (file && page.value) void replaceArt(page.value, file)
}
async function printStory() {
  if (!book.value) return
  try {
    await printPages(book.value.pages.map((item, index) => ({ title: index === 0 ? book.value!.title || t('Untitled story') : undefined, image: item.image, text: item.text, number: `${index + 1} / ${book.value!.pages.length}` })), 'illustrated')
  } catch { notice.value = 'Could not prepare the pages for printing. Check your images and try again.' }
}
</script>

<style scoped>
.library, .preset-preview { background: var(--tb-panel); padding: .75rem; border-radius: var(--tb-radius); margin: .75rem 0; }
.library, .preset-title { font-size: .8125rem; }
.saved-person { display: grid; grid-template-columns: 3rem minmax(0, 1fr); gap: .5rem; align-items: center; padding: .6rem 0; border-top: 1px solid var(--tb-border); overflow-wrap: anywhere; }
.saved-person img { width: 3rem; height: 3rem; object-fit: cover; border-radius: var(--tb-radius); }
.saved-person small { display: block; color: var(--tb-muted); }
.saved-person .creation-actions { grid-column: 1 / -1; }
.preset-buttons { display: flex; flex-wrap: wrap; gap: .4rem; }
.preset-buttons button[aria-pressed=true] { color: var(--tb-on-accent); background: var(--tb-accent); border-color: var(--tb-accent); }
.preset-preview { margin: 0; line-height: 1.6; }
@media (min-width: 850px) {
  .saved-person { grid-template-columns: 3rem minmax(0, 1fr) auto; }
  .saved-person .creation-actions { grid-column: auto; gap: 1rem; }
}
.cast .helper { margin: .6rem 0; }
.person { display: grid; grid-template-columns: 4rem minmax(0, 1fr); gap: .75rem; margin: 1rem 0; align-items: start; }
.person img, .cast-picker img { width: 4rem; aspect-ratio: 1; object-fit: cover; border-radius: var(--tb-radius); }
.person .creation-block { margin: 0; min-width: 0; grid-template-columns: minmax(0,1fr); }
.my-styles { display: grid; grid-template-columns: minmax(0, 1fr); gap: .5rem; border-top: 1px solid var(--tb-border); margin-top: .4rem; padding-top: .75rem; }
.style-save, .style-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .6rem; align-items: center; }
.style-row .story-button { text-align: left; overflow-wrap: anywhere; }
.style-row small { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--tb-muted); }
.person input, .style-save input { min-width: 0; padding: .5rem; border: 1px solid var(--tb-border); background: var(--tb-panel); border-radius: var(--tb-radius); color: inherit; }
.cast-picker, .person { font-size: .8125rem; }
.cast-picker label { display: inline-flex; align-items: center; gap: .4rem; margin: .5rem .7rem .5rem 0; overflow-wrap: anywhere; max-width: 100%; }
.cast-picker img { width: 2rem; }
.cast-picker input { accent-color: var(--tb-accent); }

.storybook { flex: 1; min-height: 0; min-width: 0; display: flex; flex-direction: column; color: var(--tb-text); background: var(--tb-bg); font-family: var(--tb-font-ui); }
.story-layout { flex: 1; min-height: 0; overflow: auto; scrollbar-gutter: stable; }
.story-main { max-width: 68rem; margin: auto; padding: 1.75rem 1.5rem 2.5rem; }
button { cursor: pointer; }
button:disabled { cursor: not-allowed; }
.storybook :is(button, input, textarea, select, summary, a):focus-visible, .mode-tabs button:focus-visible { outline: 2px solid var(--tb-focus); outline-offset: 2px; }
.story-button, .art-actions button { border: 1px solid var(--tb-border); background: var(--tb-panel); color: var(--tb-text); border-radius: var(--tb-radius); padding: .5rem .875rem; font: 500 .8125rem/1.35 var(--tb-font-ui); }
.story-button.primary { background: var(--tb-accent); border-color: var(--tb-accent); color: var(--tb-on-accent); font-weight: 600; }
.mode-tabs { display: inline-flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 2px; padding: 4px; border-radius: var(--tb-radius); background: var(--tb-panel); border: 1px solid var(--tb-border); }
.mode-tabs button { padding: .45rem .875rem; border-radius: var(--tb-radius); color: var(--tb-text); font-size: .8125rem; }
.mode-tabs button[aria-pressed=true] { background: var(--tb-accent); color: var(--tb-on-accent); font-weight: 600; }
.book-tools { display: grid; gap: .75rem; margin-bottom: 1rem; padding: 1rem 1.25rem; background: var(--tb-card); border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); }
.tool-columns, .page-art { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 18rem),1fr)); gap: 1rem; align-items: start; }
.page-art .illustration-fields { grid-template-columns: 1fr; }
.page-art .illustration-fields, .page-art .story-art { margin-top: 0; }
.page-art textarea { margin-top: .65rem; }
.editor-shell { display: grid; grid-template-columns: 5.25rem minmax(0,1fr); gap: 1.25rem; padding: 1.25rem; border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); background: var(--tb-card); }
.page-list { display: flex; flex-direction: column; align-items: start; gap: .75rem; }
.page-thumb { display: grid; gap: 6px; width: 100%; padding: 6px; border: 2px solid transparent; border-radius: var(--tb-radius); background: var(--tb-bg); }
.page-thumb[aria-current] { border-color: var(--tb-accent); background: var(--tb-accent-soft); }
.thumb-image { display: block; aspect-ratio: 4 / 3; background: var(--tb-hover); border-radius: var(--tb-radius); overflow: hidden; }
.thumb-image img { width: 100%; height: 100%; object-fit: cover; }
.thumb-meta { display: flex; align-items: center; justify-content: space-between; font: .6875rem/1.5 var(--tb-font-ui); font-variant-numeric: tabular-nums; color: var(--tb-muted); }
.thumb-meta i { width: 7px; height: 7px; border-radius: 50%; background: var(--tb-success); }
.thumb-meta i.missing { background: var(--tb-warning); }
.review-mark { color: var(--tb-warning); font-weight: 700; }
.review-panel { display: grid; gap: .75rem; margin-top: .75rem; }
.review-panel p[lang] { white-space: pre-wrap; margin-block: .5rem; }
.review-panel .story-button + .story-link { margin-left: .875rem; }
.editor-main { min-width: 0; border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); padding: 1.375rem 1.5rem; background: var(--tb-panel); display: grid; align-content: start; gap: 1rem; }
.book-title, .block-top, .field-label, .creation-actions, .art-actions, .page-actions { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .5rem; }
.book-title { padding-bottom: 1rem; border-bottom: 1px solid var(--tb-border); }
.book-title input { min-width: 0; flex: 1 1 12rem; font-weight: 600; padding: .45rem; color: var(--tb-text); background: transparent; }
.editor-block, .illustration-settings { background: var(--tb-bg); border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); padding: 1rem; }
.block-top { font-size: .75rem; margin-bottom: .875rem; }
.block-top span { padding: .2rem .5rem; border-radius: var(--tb-radius); color: var(--tb-muted); background: var(--tb-hover); }
.field-grid, .illustration-fields { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: .875rem; }
.field-grid label, .field-label, .illustration-fields label, .creation-block label { color: var(--tb-muted); font-size: .8125rem; }
.field-grid > label, .field-grid > div { display: grid; grid-template-rows: minmax(2rem,auto) 1fr; align-items: center; }
textarea, select { width: 100%; background: var(--tb-panel); color: var(--tb-text); border: 1px solid var(--tb-border); border-radius: var(--tb-radius); padding: .625rem .75rem; }
.book-title input::placeholder, textarea::placeholder { color: var(--tb-muted); opacity: 1; }
textarea { resize: vertical; font-family: inherit; font-size: .9375rem; line-height: 1.55; }
.draft-heading { display: flex; justify-content: space-between; gap: .5rem; align-items: baseline; }
.draft-heading small { font-variant-numeric: tabular-nums; }
.field-grid { grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); align-items: stretch; }
.field-grid textarea { font-family: var(--tb-font-reading); font-size: 1.0625rem; line-height: 1.8; padding: 1rem 1.125rem; min-height: 12rem; align-self: stretch; background: var(--tb-card); }
.field-grid textarea:lang(zh-CN) { font-family: inherit; font-size: 1rem; line-height: 1.9; }
.field-grid textarea:focus { box-shadow: 0 0 0 3px var(--tb-accent-soft); }
select { width: auto; max-width: 100%; }
.story-button:not(.primary):hover:enabled, .art-actions button:hover:enabled, .page-turns button:hover:enabled,
.mode-tabs button[aria-pressed=false]:hover:enabled { background: var(--tb-hover); color: var(--tb-text); }
.story-button.primary:hover:enabled, .audio-play:hover:enabled { background: var(--tb-accent-hover); }
.storybook :is(textarea, select):focus { border-color: var(--tb-focus); }
.storybook :is(input, select, textarea):disabled { cursor: not-allowed; }
.storybook button:disabled { color: var(--tb-muted); }
.story-link:disabled { text-decoration: none; }
.storybook .story-button:disabled, .art-actions button:disabled, .audio-play:disabled {
  background: var(--tb-hover); border-color: var(--tb-border);
}
.feedback, .helper, .batch-progress, .batch-result, .story-notice, .story-error { font-size: .8125rem; line-height: 1.55; overflow-wrap: anywhere; }
.feedback { padding: .75rem; border-radius: var(--tb-radius); color: var(--tb-success); background: color-mix(in srgb, var(--tb-success) 10%, var(--tb-panel)); }
.feedback.warn { background: color-mix(in srgb, var(--tb-warning) 10%, var(--tb-panel)); color: var(--tb-warning); }
.helper, .batch-result { color: var(--tb-muted); }
.story-link, .feedback a, .helper a { color: var(--tb-accent); font-size: .8125rem; text-decoration: underline; text-underline-offset: .16em; }
.story-error, .danger { color: var(--tb-danger); }
.illustration-settings summary { cursor: pointer; font-size: .875rem; font-weight: 600; }
.creation-block, .batch-illustrations, .illustration-fields, .story-art { margin-top: .875rem; }
.creation-block, .batch-illustrations { display: grid; gap: .5rem; }
.art-actions, .page-actions { justify-content: flex-start; }
.story-art img { display: block; max-width: 100%; max-height: 15rem; margin: auto auto .75rem; border-radius: var(--tb-radius); }
.art-empty { display: flex; gap: .4rem; align-items: center; padding: .75rem 0; color: var(--tb-muted); font-size: .8125rem; }
.illustration-fields small { display: block; }
.story-navigation { max-width: 100%; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .75rem; width: fit-content; min-width: min(100%, 44rem); margin: 1.375rem auto 0; padding: .5rem .875rem; background: var(--tb-panel); border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); box-shadow: var(--tb-shadow-float); }
.page-turns, .play-controls { display: flex; align-items: center; flex-wrap: wrap; gap: .5rem; }
.page-turns span { font: .75rem var(--tb-font-ui); font-variant-numeric: tabular-nums; color: var(--tb-muted); }
.play-controls { flex: 1; }
.audio-play { display: grid; place-items: center; width: 2.25rem; aspect-ratio: 1; border-radius: 50%; background: var(--tb-accent); color: var(--tb-on-accent); }
.audio-label { font-size: .75rem; color: var(--tb-muted); }
.audio-progress { flex: 1 1 3rem; max-width: 100%; min-width: 2rem; height: .25rem; accent-color: var(--tb-accent); }
.page-turns button { width: 2.25rem; min-height: 2.25rem; background: var(--tb-bg); border: 1px solid var(--tb-border); border-radius: 50%; font-size: 1.25rem; }
@container storybook (max-width: 860px) {
  .story-main { padding: 1.125rem 1rem 2rem; }
  .editor-shell { grid-template-columns: minmax(0,1fr); padding: .75rem; }
  .page-list { flex-direction: row; overflow-x: auto; align-items: center; }
  .page-thumb { flex: 0 0 4rem; }
  .page-list .story-link { flex: none; }
  .editor-main { padding: 1rem; }
}
@container storybook (max-width: 580px) {
  .mode-tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); width: 100%; }
  .mode-tabs button { padding-inline: .25rem; overflow-wrap: anywhere; line-height: 1.35; }
  .field-grid, .illustration-fields { grid-template-columns: minmax(0,1fr); }
  .story-navigation { justify-content: center; }
  .play-controls { justify-content: center; }
}
@media (prefers-reduced-motion: no-preference) {
  .story-spread { display: grid; isolation: isolate; perspective: 75rem; }
  .story-spread > article { grid-area: 1 / 1; align-self: start; }
  .turn-forward-leave-active, .turn-back-leave-active { z-index: 1; pointer-events: none; transform-origin: left center; transition: transform .42s ease-in, opacity .42s ease-in; }
  .turn-back-leave-active { transform-origin: right center; }
  .turn-forward-leave-to { transform: rotateY(-88deg); opacity: .25; }
  .turn-back-leave-to { transform: rotateY(88deg); opacity: .25; }
}
</style>
