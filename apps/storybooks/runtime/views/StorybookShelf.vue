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
              <img v-if="book.cover" class="book-cover" :src="book.cover" alt="" loading="lazy" decoding="async" />
              <TypeCover v-else :title="book.title" :excerpt="book.excerpt" class="book-cover" />
              <h2 :id="`book-title-${index}`">{{ book.title.trim() || t('Untitled story {number}', { number: index + 1 }) }}</h2>
              <p>{{ book.page > 1 ? t('Page {number} of {total}', { number: book.page, total: book.count }) : book.count === 1 ? t('1 page') : t('{count} pages', { count: book.count }) }}</p>
            </article>
          </RouterLink>
        </li>
      </ul>
    </section>
  </MainLayout>
</template>

<script setup lang="ts">
import { onMounted, ref, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import MainLayout from '@/layouts/MainLayout.vue'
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
</style>
