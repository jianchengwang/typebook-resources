import isEqual from 'lodash-es/isEqual.js'
import { records } from './records.ts'
import { artPresets, validCharacter, type StoryCharacter, newStorybook, storybookKey, validateStorybook, type IllustrationOrigin, type Storybook } from './storybook.ts'

const STORYBOOK_PREFIX = records.prefix + 'book:'
export interface StorybookSummary { id: string; title: string }
export interface StorybookAlbum extends StorybookSummary {
  pages: { id: string; number: number; image: string }[]
}

export const activeStorybookKey = 'active'
export const storyPageSetting = (bookId: string) => `page:${bookId}`

/** Resolve album links against today's book, including after a page was moved or removed. */
export async function openStorybookPage(bookId: string, pageId: string) {
  try {
    const ownerId = records.ownerId()
    await checkAlbumOwner(ownerId)
    const book = await loadStorybook(bookId)
    if (!book?.pages.some(page => page.id === pageId)) return false
    await checkAlbumOwner(ownerId)
    records.settings.setItem(activeStorybookKey, bookId)
    records.settings.setItem(storyPageSetting(bookId), pageId)
    return true
  } catch { return false }
}

/** Keep only the cover and display metadata; don't retain a whole library of page images. */
export async function listStorybookShelf() {
  await Promise.all([...writes.values()])
  const db = records
  const cards: (StorybookSummary & { cover: string; excerpt: string; count: number; page: number })[] = []
  for (const key of await db.keys()) {
    if (!key.startsWith(STORYBOOK_PREFIX)) continue
    const book = await db.get(key)
    if (!validateStorybook(book)) continue
    const id = key.slice(STORYBOOK_PREFIX.length)
    const savedPage = records.settings.getItem(storyPageSetting(id))
    const page = book.pages.findIndex(p => p.id === savedPage) + 1
    cards.push({ id, title: book.title, count: book.pages.length, page,
      cover: book.pages.find(p => p.image)?.image || '', excerpt: book.pages.find(p => p.text.trim())?.text.trim().slice(0, 180) || book.idea?.trim().slice(0, 180) || '' })
  }
  const active = records.settings.getItem(activeStorybookKey)
  return cards.sort((a, b) => Number(b.id === active) - Number(a.id === active) || a.title.localeCompare(b.title))
}

function albumPages(book: Storybook) {
  return book.pages.flatMap((page, index) => page.image ? [{ id: page.id, number: index + 1, image: page.image }] : [])
}

const checkAlbumOwner = records.assertOwner

/** Keep only titles in the picker. Loading all page data at once can exhaust
 * browser memory, especially with large uploaded illustrations. */
export async function listIllustratedBooks(ownerId: string, destinationId: string) {
  await checkAlbumOwner(ownerId)
  const books: StorybookSummary[] = []
  const db = records
  for (const key of await db.keys()) {
    if (!key.startsWith(STORYBOOK_PREFIX)) continue
    const id = key.slice(STORYBOOK_PREFIX.length)
    if (!id || id === destinationId) continue
    await writes.get(id)
    const book = await db.get(key)
    if (validateStorybook(book) && book.pages.some(page => page.image)) books.push({ id, title: book.title })
  }
  await checkAlbumOwner(ownerId)
  return books.sort((a, b) => a.title.localeCompare(b.title))
}

export async function readIllustrationAlbum(ownerId: string, bookId: string): Promise<StorybookAlbum> {
  await checkAlbumOwner(ownerId)
  const book = await loadStorybook(bookId)
  await checkAlbumOwner(ownerId)
  if (!book) throw new Error('Could not load storybooks. Check browser storage and try again.')
  return { id: bookId, title: book.title, pages: albumPages(book) }
}

/** After decoding, revalidate the exact preview, not just a page position
 * that might now point to another picture after an edit in another tab. */
export async function matchesAlbumPreview(ownerId: string, origin: IllustrationOrigin, image: string) {
  const album = await readIllustrationAlbum(ownerId, origin.bookId)
  return album.title === origin.title && album.pages.some(page =>
    page.id === origin.pageId && page.number === origin.number && page.image === image)
}

export async function listStorybookAlbums(): Promise<StorybookAlbum[]> {
  await Promise.all([...writes.values()])
  const albums: StorybookAlbum[] = []
  for (const { key, value } of await records.entries(STORYBOOK_PREFIX)) {
    if (!validateStorybook(value)) continue
    const pages = albumPages(value)
    if (pages.length) albums.push({ id: key.slice(STORYBOOK_PREFIX.length), title: value.title, pages })
  }
  return albums
}

// Serialize saves and deletion for each book, including a last save on deactivation.
const writes = new Map<string, Promise<void>>()
records.registerLocalDataFlusher(async () => { await Promise.all([...writes.values()]) })
function enqueue(bookId: string, work: () => Promise<void>): Promise<void> {
  const previous = writes.get(bookId) || Promise.resolve()
  const next = previous.catch(() => {}).then(work)
  writes.set(bookId, next)
  void next.finally(() => { if (writes.get(bookId) === next) writes.delete(bookId) }).catch(() => {})
  return next
}

export async function listStorybooks(): Promise<StorybookSummary[]> {
  await Promise.all([...writes.values()])
  const database = records
  const keys = (await database.keys()).filter(key => key.startsWith(STORYBOOK_PREFIX))
  const books: StorybookSummary[] = []
  for (const key of keys) {
    const value = await database.get(key)
    books.push({ id: key.slice(STORYBOOK_PREFIX.length), title: typeof value?.title === 'string' ? value.title : '' })
  }
  return books
}

export async function loadStorybook(bookId: string): Promise<Storybook | null> {
  await writes.get(bookId)?.catch(() => {})
  const database = records
  const key = storybookKey(bookId)
  const value = await database.get(key)
  // A corrupt null record must not be mistaken for an absent, editable book.
  if (value === null && !(await database.keys()).includes(key)) return null
  if (!validateStorybook(value)) throw new Error('The saved storybook could not be loaded.')
  return value
}
export async function createStorybookDraft(idea = ''): Promise<string> {
  const id = crypto.randomUUID()
  const book = newStorybook()
  if (idea) book.idea = idea
  await saveStorybook(id, book, records.ownerId())
  return id
}
// Per editor, never persisted. Advance only after a successful commit, inside
// the per-book queue so consecutive local saves see their own predecessor.
export interface StorybookRevision { saved: Storybook | null }
export class StorybookConflict extends Error {}

export async function isCurrentStorybook(bookId: string, revision: StorybookRevision) {
  return isEqual(await loadStorybook(bookId), revision.saved)
}

// A page may have a pending local draft. Compare storage to the editor's
// last acknowledged revision, not to unsaved English. The editor independently
// pins the live page ID, index and text. Do not flush or rewrite the draft.
export async function canCopyStory(ownerId: string, bookId: string, revision: StorybookRevision) {
  try {
    await checkAlbumOwner(ownerId)
    if (!bookId || !revision.saved || !await isCurrentStorybook(bookId, revision)) return false
    await checkAlbumOwner(ownerId)
    return true
  } catch { return false }
}

export function saveStorybook(bookId: string, book: Storybook, ownerId: string, revision?: StorybookRevision): Promise<void> {
  const snapshot: Storybook = JSON.parse(JSON.stringify(book))
  if (!validateStorybook(snapshot)) return Promise.reject(new Error('The storybook is invalid.'))
  const key = storybookKey(bookId)
  return enqueue(bookId, async () => {
    await records.write([{ key, value: snapshot }], ownerId, revision ? [{
      prefix: key,
      check(rows) {
        const row = rows.find(entry => entry.key === key)
        if (row ? !isEqual(row.value, revision.saved) : revision.saved !== null) {
          throw new StorybookConflict('Storybook changed in another tab.')
        }
      }
    }] : [])
    if (revision) revision.saved = snapshot
  })
}
export function deleteStorybook(bookId: string, ownerId: string): Promise<void> {
  return enqueue(bookId, async () => {
    await records.write([{ key: storybookKey(bookId), delete: true }], ownerId)
    records.settings.removeItem(storyPageSetting(bookId))
  })
}


const characterPrefix = records.prefix + 'character:'

export async function savedCharacters(ownerId: string): Promise<StoryCharacter[]> {
  await checkAlbumOwner(ownerId)
  const rows = await records.entries(characterPrefix)
  await checkAlbumOwner(ownerId)
  return rows.flatMap(({ key, value }) => validCharacter(value) && key === characterPrefix + value.id && value.name.trim()
    ? [value] : []).sort((a, b) => a.name.localeCompare(b.name))
}

export async function writeCharacter(ownerId: string, person: StoryCharacter, remove = false) {
  if (!validCharacter(person) || !person.name.trim()) throw new Error('Invalid character')
  const { id, name, description, photo } = person
  const key = characterPrefix + id
  await records.write([remove ? { key, delete: true } : { key, value: { id, name, description, photo } }], ownerId)
}

export type SavedArtStyle = Pick<Storybook, 'artPreset' | 'visualStyle'> & { name: string }
const stylePrefix = records.prefix + 'style:'
function validStyle(style: SavedArtStyle) {
  return !!style && typeof style.name === 'string' && style.name.length <= 60 && !!style.name.trim() &&
    typeof style.visualStyle === 'string' && style.visualStyle.length <= 2000 &&
    (style.artPreset === undefined ? !!style.visualStyle.trim() :
      typeof style.artPreset === 'string' && Object.hasOwn(artPresets, style.artPreset))
}

export async function savedStyles(ownerId: string): Promise<SavedArtStyle[]> {
  await checkAlbumOwner(ownerId)
  const rows = await records.entries(stylePrefix)
  await checkAlbumOwner(ownerId)
  return rows.flatMap(({ key, value }) => validStyle(value) && key === stylePrefix + value.name.trim()
    ? [value] : []).sort((a, b) => a.name.localeCompare(b.name))
}

export async function writeStyle(ownerId: string, style: SavedArtStyle, remove = false) {
  if (!validStyle(style)) throw new Error('Invalid style')
  const name = style.name.trim()
  const key = stylePrefix + name
  const { artPreset, visualStyle } = style
  await records.write([remove ? { key, delete: true } : { key, value: { name, artPreset, visualStyle } }], ownerId)
}
