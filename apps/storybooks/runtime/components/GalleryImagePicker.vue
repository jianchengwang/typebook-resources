<template>
  <el-dialog :model-value="visible" :title="t('Add from materials')" width="min(760px, calc(100vw - 32px))" append-to-body align-center :close-on-click-modal="!busy" :close-on-press-escape="!busy" :show-close="!busy" @update:model-value="emit('update:visible', $event)">
    <div class="gallery-picker" :aria-busy="loading || busy">
      <div v-if="destination === 'storybook' && story" class="picker-filters picker-sources" role="group" :aria-label="t('Source')">
        <button type="button" :class="!inAlbums ? 'btn-primary' : 'btn-secondary'" :aria-pressed="!inAlbums" @click="switchSource(false)">{{ t('Generated images') }}</button>
        <button type="button" :class="inAlbums ? 'btn-primary' : 'btn-secondary'" :aria-pressed="inAlbums" @click="switchSource(true)">{{ t('Storybook albums') }}</button>
      </div>
      <div v-if="inAlbums && books.length" class="picker-filters">
        <label><span>{{ t('Source story') }}</span>
          <select v-model="albumId" class="input" :disabled="busy" @change="loadAlbum()">
            <option v-for="item in books" :key="item.id" :value="item.id">{{ item.title.trim() || t('Untitled story') }}</option>
          </select>
        </label>
      </div>
      <div v-else-if="!inAlbums" class="picker-filters">
        <label><span>{{ t('Material folders') }}</span><select v-model="folder" class="input" :disabled="busy"><option value="all">{{ t('All images') }}</option><option value="unfiled">{{ t('Unfiled') }}</option><option v-for="item in folders" :key="item.id" :value="item.id">{{ item.name }}</option></select></label>
        <label><span>{{ t('Search images') }}</span><input v-model="query" class="input" type="search" :placeholder="t('Search by prompt or model')" :disabled="busy" /></label>
      </div>
      <p v-if="loading" role="status">{{ t('Loading...') }}</p>
      <p v-else-if="error" role="alert">{{ t(error) }} <button type="button" class="btn-ghost" @click="inAlbums ? loadAlbum(true) : load()">{{ t('Retry') }}</button></p>
      <p v-else-if="inAlbums && !filtered.length" class="picker-empty">{{ t('No illustrations in other stories yet.') }}</p>
      <p v-else-if="!inAlbums && !images.length" class="picker-empty">{{ t(destination === 'storybook' ? 'No generated images. Try Storybook albums.' : 'No saved images yet. Choose Save to materials in an image preview.') }}</p>
      <p v-else-if="!filtered.length" class="picker-empty">{{ t('No images match your search.') }}</p>
      <div v-else class="picker-grid" :class="{ 'album-grid': inAlbums }" role="group" :aria-label="t(destination === 'storybook' ? 'Choose an illustration' : 'Choose images for the whiteboard')">
        <button v-for="image in filtered" :key="image.id" type="button" class="picker-image" :class="{ 'is-selected': selected.has(image.id) }" :aria-pressed="selected.has(image.id)" :aria-label="image.title || t('Generated image')" :disabled="busy || broken.has(image.id) || (destination !== 'storybook' && !selected.has(image.id) && selected.size >= selectionLimit)" @click="toggle(image.id)">
          <LibraryImage v-if="!('origin' in image) && !broken.has(image.id)" :owner="ownerId" :resource="image" :alt="image.title" @error="markBroken(image.id)" />
          <img v-else-if="'origin' in image && !broken.has(image.id)" :src="image.dataUrl" :alt="image.title || t('Generated image')" loading="lazy" @error="markBroken(image.id)" />
          <span v-else>{{ t('Could not load the selected image.') }}</span>
          <span class="picker-check" aria-hidden="true">{{ selected.has(image.id) ? '✓' : '+' }}</span>
          <span class="picker-caption">{{ 'origin' in image ? t('Page {number}', { number: image.origin.number }) : image.title || t('Generated image') }}</span>
        </button>
      </div>
    </div>
    <template #footer>
      <div class="picker-footer">
        <span role="status">{{ inAlbums ? t('Only the illustration is copied. The original story stays unchanged.') : destination === 'storybook' ? t('Choose one image for this page.') : t('Select up to 10 images. Selected: {count}', { count: selected.size }) }}</span>
        <button type="button" class="btn-secondary" :disabled="busy" @click="emit('update:visible', false)">{{ t('Cancel') }}</button>
        <button type="button" class="btn-primary" :disabled="loading || busy || !selected.size" @click="confirm">{{ t(busy ? 'Adding images…' : inAlbums ? 'Copy illustration' : destination === 'storybook' ? 'Use illustration' : 'Add to whiteboard') }}</button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from 'vue'
import { ElDialog } from 'element-plus'
import 'element-plus/es/components/dialog/style/css'
import { useI18n } from '@/i18n'
import { localProfileSnapshot } from '@/utils/localDatabase'
import { materialDirectory,getLibraryItem } from '@/utils/materialDirectory'
import type { LibraryListing } from '@/utils/libraryIndex'
import LibraryImage from '@/components/artifacts/LibraryImage.vue'
import { GALLERY_CHANGED_EVENT, type GalleryImage, type GalleryFolder } from '@/utils/localGallery'
import { useBookStore } from '@/official/storybooks/composables/useBookStore'
import { type StorybookAlbum, type StorybookSummary } from '@/official/storybooks/utils/storybookStorage'
import type { IllustrationOrigin } from '@/official/storybooks/utils/storybook'
const props = withDefaults(defineProps<{ visible: boolean; story?: { bookId: string; ownerId: string }; busy?: boolean; destination?: 'whiteboard' | 'storybook' }>(), { destination: 'whiteboard' })
const { listIllustratedBooks, readIllustrationAlbum } = useBookStore()
const selectionLimit = computed(() => props.destination === 'storybook' ? 1 : 10)
const emit = defineEmits<{
  (event: 'update:visible', value: boolean): void
  (event: 'copy', origin: IllustrationOrigin, image: string, ownerId: string): void
  (event: 'confirm', images: GalleryImage[], ownerId: string): void
}>()
const { t } = useI18n()
const images = ref<Extract<LibraryListing,{kind:'image'}>[]>([]), folders = ref<GalleryFolder[]>([])
const selected = ref(new Set<string>()), folder = ref('all'), query = ref(''), loading = ref(false), error = ref('')
const inAlbums = ref(false), books = ref<StorybookSummary[]>([]), albumId = ref('')
const album = ref<StorybookAlbum>()
const broken = ref(new Set<string>())
let ownerId = '', loadVersion = 0
const albumImages = computed(() => {
  const source = album.value
  if (!source) return []
  const title = source.title.trim() || t('Untitled story')
  return source.pages.map(page => ({
    id: JSON.stringify([source.id, page.id]), dataUrl: page.image,
    title: t('{title} · Page {number}', { title, number: page.number }),
    origin: { bookId: source.id, title: source.title, pageId: page.id, number: page.number }
  }))
})
const filteredGallery = computed(() => {
  const search = query.value.trim().toLocaleLowerCase()
  return images.value.filter(image => (folder.value === 'all' || (folder.value === 'unfiled' ? !image.folder : image.folder === folder.value)) &&
    (!search || `${image.title} ${image.model}`.toLocaleLowerCase().includes(search)))
})
const filtered = computed(() => inAlbums.value ? albumImages.value : filteredGallery.value)
// A story applies one visible illustration. Whiteboards intentionally collect
// several images across searches and folders, so keep their selection intact.
watch(filtered, visible => {
  if (props.destination === 'storybook' && selected.value.size && !visible.some(image => selected.value.has(image.id))) {
    selected.value.clear()
  }
})
function switchSource(toAlbums: boolean) {
  if (props.busy || inAlbums.value === toAlbums) return
  selected.value.clear()
  inAlbums.value = toAlbums
  images.value = []; folders.value = []; books.value = []; album.value = undefined
  if (toAlbums) void loadAlbum(true)
  else void load()
}
async function loadAlbum(refreshBooks = false) {
  const story = props.story
  if (!story || !inAlbums.value || props.destination !== 'storybook') return
  const version = ++loadVersion
  loading.value = true; error.value = ''; album.value = undefined
  selected.value.clear(); broken.value.clear()
  try {
    if (refreshBooks) {
      const sources = await listIllustratedBooks(story.ownerId, story.bookId)
      if (version !== loadVersion || !props.visible) return
      books.value = sources
      if (!sources.some(item => item.id === albumId.value)) albumId.value = sources[0]?.id || ''
    }
    if (!albumId.value || albumId.value === story.bookId) return
    const source = await readIllustrationAlbum(story.ownerId, albumId.value)
    if (version !== loadVersion || !props.visible) return
    const entry = books.value.find(item => item.id === source.id)
    if (entry) entry.title = source.title
    ownerId = story.ownerId
    album.value = source
  } catch {
    if (version === loadVersion) { books.value = []; error.value = 'Could not load storybooks. Check browser storage and try again.' }
  } finally { if (version === loadVersion) loading.value = false }
}
async function load(autoAlbums = false) {
  const version = ++loadVersion
  loading.value = true; error.value = ''
  try {
    const contents = await materialDirectory(props.story?.ownerId??localProfileSnapshot().id)
    const pictures=contents.files.filter(item=>item.kind==='image')
    if (version !== loadVersion || !props.visible) return
    if (autoAlbums && props.story && !pictures.length) { switchSource(true); return }
    broken.value.clear()
    if (ownerId && ownerId !== contents.ownerId) selected.value = new Set()
    ownerId = contents.ownerId
    images.value = pictures; folders.value = contents.folders
    selected.value = new Set([...selected.value].filter(id => images.value.some(image => image.id === id)))
    if (!['all', 'unfiled'].includes(folder.value) && !folders.value.some(item => item.id === folder.value)) folder.value = 'all'
  } catch {
    if (version === loadVersion) { images.value = []; selected.value = new Set(); error.value = 'Could not load materials. Try again.' }
  } finally { if (version === loadVersion) loading.value = false }
}
function markBroken(id: string) {
  broken.value.add(id)
  selected.value.delete(id)
}
function toggle(id: string) {
  if (selected.value.has(id)) selected.value.delete(id)
  else if (props.destination === 'storybook') selected.value = new Set([id])
  else if (selected.value.size < selectionLimit.value) selected.value.add(id)
}
async function confirm() {
  if (props.busy || loading.value) return
  if (inAlbums.value) {
    const chosen = albumImages.value.find(image => selected.value.has(image.id) && !broken.value.has(image.id))
    if (chosen) emit('copy', chosen.origin, chosen.dataUrl, ownerId)
    return
  }
  const candidates = props.destination === 'storybook' ? filteredGallery.value : images.value
  const chosen = candidates.filter(image => selected.value.has(image.id))
  if(!chosen.length)return
  const version=++loadVersion
  const owner=ownerId
  loading.value=true
  try{
    const images=await Promise.all(chosen.map(async item=>{
      const image=await getLibraryItem(owner,item)
      if(!('dataUrl' in image))throw Error('Missing image.')
      return image
    }))
    if(version===loadVersion && props.visible && !props.busy && owner===ownerId)emit('confirm',images,owner)
  }catch{
    if(version===loadVersion)error.value='Could not load materials. Try again.'
  }finally{if(version===loadVersion)loading.value=false}
}
function refresh() { if (props.visible && !props.busy && !inAlbums.value) void load() }
watch(() => props.visible, visible => {
  inAlbums.value = false; books.value = []; album.value = undefined; albumId.value = ''; broken.value.clear()
  if (visible) { selected.value = new Set(); folder.value = 'all'; query.value = ''; ownerId = ''; void load(true) }
  else { ++loadVersion; images.value = []; folders.value = []; selected.value = new Set() }
}, { immediate: true })
onMounted(() => window.addEventListener(GALLERY_CHANGED_EVENT, refresh))
onUnmounted(() => { ++loadVersion; window.removeEventListener(GALLERY_CHANGED_EVENT, refresh) })
</script>

<style scoped>
.gallery-picker { min-width: 0; color: var(--tb-text); }
.picker-filters { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 16px; }
.picker-filters select { min-width: 0; width: 100%; }
.picker-filters label { min-width: 0; display: grid; gap: 6px; flex: 1 1 180px; font-size: 13px; color: var(--tb-muted); }
.picker-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 12px; max-height: 50dvh; overflow-y: auto; padding: 3px; }
.picker-image { position: relative; min-width: 0; overflow: hidden; text-align: left; border: 1px solid var(--tb-border); border-radius: 8px; background: var(--tb-card); }
.picker-image img { display: block; width: 100%; aspect-ratio: 1; object-fit: contain; background: var(--tb-bg); }
.album-grid { grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr)); }
.album-grid .picker-image img { aspect-ratio: 16 / 9; max-height: 32dvh; }
.picker-image.is-selected { border-color: var(--tb-accent); box-shadow: 0 0 0 2px var(--tb-accent); }
.picker-image:focus-visible { outline: 2px solid var(--tb-accent); outline-offset: 3px; }
.picker-image:disabled { opacity: .5; }
.picker-check { position: absolute; top: 8px; right: 8px; display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: var(--tb-card); color: var(--tb-text); border: 1px solid var(--tb-border); }
.is-selected .picker-check { background: var(--tb-accent); color: var(--tb-on-accent); }
.picker-caption { display: block; padding: 8px; font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.picker-empty { padding: 32px 0; color: var(--tb-muted); }
.picker-footer { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 8px; }
.picker-footer > span { flex: 1 1 180px; text-align: left; font-size: 12px; color: var(--tb-muted); }
@media (max-width: 480px) {
  .picker-sources { gap: 6px; }
  .picker-sources button { flex: 1; padding-inline: 4px; font-size: 12px; white-space: normal; }
  .picker-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .album-grid { grid-template-columns: minmax(0, 1fr); max-height: 36dvh; }
  .picker-footer > span { flex-basis: 100%; }
}
</style>
