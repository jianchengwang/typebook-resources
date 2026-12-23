<template>
  <MainLayout>
    <section class="book-shelf page-frame" aria-labelledby="shelf-title">
      <RouterLink v-if="route.params.slug" class="apps-back" :to="'/apps/'+route.params.slug">‹ {{ t('Back to app') }}</RouterLink>
      <RouterLink v-else class="apps-back" to="/companion">‹ {{ t('Back to chat') }}</RouterLink>
      <header class="catalog-header">
        <h1 id="shelf-title" class="catalog-title">{{ t('Storybooks') }}</h1>
        <button type="button" class="btn-primary" :disabled="loading || creating" @click="create">{{ t('New storybook') }}</button>
      </header>
      <p v-if="error" role="alert">{{ t(error) }} <button v-if="loadFailed" type="button" class="shelf-retry" @click="load">{{ t('Try again') }}</button></p>
      <p v-if="loading" role="status">{{ t('Loading storybooks…') }}</p>
      <div v-else-if="!loadFailed && !books.length" class="catalog-empty shelf-empty">
        <h2 class="section-heading">{{ t('No storybooks yet') }}</h2>
        <p class="catalog-empty-hint">{{ t('Start from an idea, or make one from a conversation with your study companion.') }}</p>
      </div>
      <ul v-else-if="books.length" class="shelf-grid" role="list">
        <li v-for="(book, index) in books" :key="book.id">
          <RouterLink class="shelf-link" :to="{ name: bookRoute, params: { bookId: book.id } }" :aria-labelledby="`book-title-${index}`">
            <article>
              <div class="binding">
              <img v-if="book.cover" class="book-cover" :src="book.cover" alt="" loading="lazy" decoding="async" />
              <LighthouseArt v-else-if="samplePage(book.excerpt)" :page="samplePage(book.excerpt)" class="book-cover" />
              <TypeCover v-else :title="book.title" class="book-cover monogram" />
              </div>
              <div class="caption">
              <h2 :id="`book-title-${index}`">{{ book.title.trim() || t('Untitled story {number}', { number: index + 1 }) }}</h2>
              <p>{{ book.page > 1 ? t('Page {number} of {total}', { number: book.page, total: book.count }) : book.count === 1 ? t('1 page') : t('{count} pages', { count: book.count }) }}</p>
              <blockquote v-if="books.length===1 && book.excerpt">{{ book.excerpt }}</blockquote>
              <span class="read">{{ t('Read story') }}　→</span>
              </div>
            </article>
          </RouterLink>
        </li>
      </ul>
    </section>
  </MainLayout>
</template>

<script setup lang="ts">
import "../theme.css"
import { onMounted, ref, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import MainLayout from '@/layouts/MainLayout.vue'
import LighthouseArt from '../components/LighthouseArt.vue'
import {samplePage} from '../utils/sampleArt'
import TypeCover from '@/components/TypeCover.vue'
import { useI18n } from '@/i18n'
import { provideBookStore } from '../composables/useBookStore'
const route=useRoute()
const bookRoute=route.params.slug?'storybook-book':'companion-book'
const {createStorybookDraft,listStorybookShelf}=provideBookStore()
const { t } = useI18n(), router = useRouter()
const books = shallowRef<Awaited<ReturnType<typeof listStorybookShelf>>>([])
const loading = ref(true), loadFailed = ref(false), creating = ref(false), error = ref('')
async function load() {
  loading.value = true; loadFailed.value = false; error.value = ''
  try { books.value = await listStorybookShelf() }
  catch { loadFailed.value = true; error.value = 'Could not load storybooks. Check browser storage and try again.' }
  finally { loading.value = false }
}
async function create() {
  if (creating.value) return
  creating.value = true; error.value = ''
  try {
    const id = await createStorybookDraft()
    await router.push({ name: bookRoute, params: { bookId: id } })
  } catch { error.value = 'Could not save the storybook. Check browser storage and try again.' }
  finally { creating.value = false }
}
onMounted(load)
</script>

<style scoped>
.apps-back { display:inline-block; color:var(--tb-muted); font-size:14px; padding:.3rem 0; }
.apps-back:hover { color:var(--tb-text); }
.book-shelf { color: var(--tb-text); }
.shelf-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 13rem), 1fr)); gap: 32px 24px; list-style: none; }
.shelf-link { display: block; color: inherit; border-radius: var(--tb-radius); }
.shelf-link:focus-visible { outline: 2px solid var(--tb-accent); outline-offset: 5px; }
.book-cover { width: 100%; aspect-ratio: 4 / 3; border: 1px solid var(--tb-border); border-radius: 8px; background: var(--tb-panel); }
img.book-cover { display: block; object-fit: cover; }
.shelf-link:hover .book-cover { border-color: var(--tb-border-strong); }
.shelf-grid h2 { margin-top: .75rem; font: 500 1.25rem/1.35 var(--tb-font-reading); overflow-wrap: anywhere; }
.shelf-link:is(:hover, :focus-visible) h2, .shelf-retry { color: var(--tb-accent); text-decoration: underline; text-underline-offset: .16em; }
.shelf-grid p { margin-top: .25rem; font-size: .875rem; color: var(--tb-muted); }
.shelf-empty { display: grid; gap: .5rem; }
@media (max-width: 32rem) { .shelf-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.5rem 1rem; } }

.book-shelf { --ink:var(--tb-text); --pine:var(--tb-accent); max-width:68rem; font-family:var(--tb-font-ui); color:var(--ink); }

.book-shelf .catalog-header { border-bottom:1px solid var(--tb-border); padding-block:12px 20px; margin-bottom:26px; }
.catalog-title,.shelf-grid h2 { font-family:Georgia,"Songti SC",serif; font-weight:600; }
.book-shelf .btn-primary { background:var(--pine); color:var(--tb-on-accent); border-radius:10px; padding:10px 18px; }
.shelf-link article { display:flex; flex-direction:column; gap:18px }
.binding { min-width:0; position:relative;aspect-ratio:12/11; border-radius:5px 15px 15px 5px; overflow:hidden; box-shadow:0 3px #fffbed,0 4px #d6cebc,0 7px #245245,0 14px 22px #493b221c }
.binding:after { content:"";position:absolute;inset:0;background:linear-gradient(90deg,#0003,transparent 4%,#fff2 5%,transparent 6%);pointer-events:none }
.binding .book-cover { display:block;width:100%;height:100%;border:none;border-radius:0;aspect-ratio:auto }
.binding .monogram { display:grid;background:radial-gradient(circle at 75% 22%,#ffe5a1 0 8%,transparent 8.4%),radial-gradient(ellipse 95% 46% at 90% 108%,#163f42 99%,transparent 100%),radial-gradient(ellipse 88% 48% at 0 102%,#528078 99%,transparent 100%),#20556a;color:#fff5cd }
.monogram :deep(.type-cover-initial) { color:inherit; font:italic 5rem Georgia,serif }
.caption {min-width:0}
.caption h2 { margin:0; line-height:1.2 }
.caption p { margin-top:8px }
.read { display:none }
.shelf-grid:has(li:only-child) { grid-template-columns:1fr }
li:only-child article { flex-direction:row;align-items:center; gap:clamp(24px,5vw,72px); padding:clamp(18px,3vw,38px);border-radius:22px;border:1px solid var(--tb-border);background:var(--tb-panel) }
li:only-child .binding { width:39%; flex:none }
li:only-child h2 { font-size:clamp(26px,3.2vw,46px) }
blockquote { margin:20px 0;max-width:38ch;overflow-wrap:anywhere;font:clamp(17px,1.6vw,22px)/1.55 Georgia,"Songti SC",serif }
li:only-child .read {display:inline-block;color:var(--pine);font-weight:600;margin-top:8px}
@media(max-width:640px){
 li:only-child article{flex-direction:column;align-items:stretch}
 li:only-child .binding{width:100%;max-width:340px;margin:auto}
 .catalog-title{font-size:24px}
 .shelf-grid h2{font-size:18px}
}
</style>
