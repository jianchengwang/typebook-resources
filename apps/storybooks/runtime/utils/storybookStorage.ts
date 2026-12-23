import { localDatabase } from '../../../utils/localDatabase.ts'
import { layoutDirectory,type LayoutLabel } from '../../../utils/storageDirectory.ts'
import { RESOURCE_BODIES,restoreBodies } from '../../../utils/resourceBodies.ts'
import { isGalleryImageDataUrl } from '../../../utils/localGallery.ts'
import isEqual from 'lodash-es/isEqual.js'
import { appRecords } from '../../../platform/appRecords.ts'
import { records as defaults } from './records.ts'
import { validStyle, type SavedArtStyle, validCharacter, type StoryCharacter, newStorybook, validateStorybook, type IllustrationOrigin, type Storybook } from './storybook.ts'

export interface StorybookSummary { id: string; title: string }
export interface StorybookAlbum extends StorybookSummary {
  pages: { id: string; number: number; image: string }[]
}

export const activeStorybookKey = 'active'
export const storyPageSetting = (bookId: string) => `page:${bookId}`

export interface StorybookRevision { saved: Storybook | null }
export class StorybookConflict extends Error {}
export type {SavedArtStyle} from './storybook.ts'

const writes = new Map<string, Promise<void>>()
defaults.registerLocalDataFlusher(async () => { await Promise.all([...writes.values()]) })

export async function bookLabels(owner:string,app?:string){
  await Promise.all([...writes.values()])
  return layoutDirectory(await localDatabase().open(),owner,app)
}

// Load only the illustration on the cover, even for a twenty-page book.
export async function bookCover(owner:string,label:LayoutLabel){
  if(!label.pictures)return ''
  const db=await localDatabase().open()
  return new Promise<string>((resolve,reject)=>{
    const tx=db.transaction(['entries',RESOURCE_BODIES])
    const table=tx.objectStore('entries')
    const profile=table.get('profile'),book=table.get('entity:app-data:'+label.app+':book:'+label.id)
    tx.onabort=()=>reject(tx.error)
    book.onsuccess=()=>{
      if(!owner||profile.result?.value?.id!==owner)return reject(Error('Local data changed.'))
      const pages=book.result?.value?.pages
      if(!Array.isArray(pages))return resolve('')
      const page=pages.find(p=>p?.image)
      if(!page)return resolve('')
      restoreBodies(tx,[book.result],()=>resolve(isGalleryImageDataUrl(page.image)?page.image:''),reject,
        slot=>slot.object===page && slot.field==='image')
    }
  })
}

export function bookStore(appId?:string) {
  const records=appId ? appRecords(appId) : defaults
  const STORYBOOK_PREFIX = records.prefix + 'book:'
  const storybookKey=(id:string)=> STORYBOOK_PREFIX + id
  /** Resolve album links against today's book, including after a page was moved or removed. */
  async function openStorybookPage(bookId: string, pageId: string) {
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
  async function listStorybookShelf() {
    const owner=records.ownerId()
    const cards: (StorybookSummary & { cover: string; excerpt: string; count: number; page: number })[] = []
    for(const label of await bookLabels(owner,appId??'companion')){
      if(!label.pages.length)continue
      const {id,title,pages,excerpt}=label
      const page=pages.indexOf(records.settings.getItem(storyPageSetting(id))??'')+1
      cards.push({id,title,count:pages.length,page,cover:await bookCover(owner,label),excerpt})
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
  async function listIllustratedBooks(ownerId: string, destinationId: string) {
    await checkAlbumOwner(ownerId)
    const books=(await bookLabels(ownerId,appId??'companion'))
      .filter(item=>item.id!==destinationId && item.pictures).map(({id,title})=>({id,title}))
    await checkAlbumOwner(ownerId)
    return books.sort((a, b) => a.title.localeCompare(b.title))
  }

  async function readIllustrationAlbum(ownerId: string, bookId: string): Promise<StorybookAlbum> {
    await checkAlbumOwner(ownerId)
    const book = await loadStorybook(bookId)
    await checkAlbumOwner(ownerId)
    if (!book) throw new Error('Could not load storybooks. Check browser storage and try again.')
    return { id: bookId, title: book.title, pages: albumPages(book) }
  }

  /** After decoding, revalidate the exact preview, not just a page position
   * that might now point to another picture after an edit in another tab. */
  async function matchesAlbumPreview(ownerId: string, origin: IllustrationOrigin, image: string) {
    const album = await readIllustrationAlbum(ownerId, origin.bookId)
    return album.title === origin.title && album.pages.some(page =>
      page.id === origin.pageId && page.number === origin.number && page.image === image)
  }

  async function listStorybookAlbums(): Promise<StorybookAlbum[]> {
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
  function enqueue(bookId: string, work: () => Promise<void>): Promise<void> {
    const previous = writes.get(storybookKey(bookId)) || Promise.resolve()
    const next = previous.catch(() => {}).then(work)
    writes.set(storybookKey(bookId), next)
    void next.finally(() => { if (writes.get(storybookKey(bookId)) === next) writes.delete(storybookKey(bookId)) }).catch(() => {})
    return next
  }

  async function listStorybooks(): Promise<StorybookSummary[]> {
    return (await bookLabels(records.ownerId(),appId??'companion')).map(({id,title})=>({id,title}))
  }

  async function loadStorybook(bookId: string): Promise<Storybook | null> {
    await writes.get(storybookKey(bookId))?.catch(() => {})
    const database = records
    const key = storybookKey(bookId)
    const value = await database.get(key)
    // A corrupt null record must not be mistaken for an absent, editable book.
    if (value === null && !(await database.keys()).includes(key)) return null
    if (!validateStorybook(value)) throw new Error('The saved storybook could not be loaded.')
    return value
  }
  async function createStorybookDraft(idea = ''): Promise<string> {
    const id = crypto.randomUUID()
    const book = newStorybook()
    if (idea) book.idea = idea
    await saveStorybook(id, book, records.ownerId())
    return id
  }
  // Per editor, never persisted. Advance only after a successful commit, inside
  // the per-book queue so consecutive local saves see their own predecessor.

  async function isCurrentStorybook(bookId: string, revision: StorybookRevision) {
    return isEqual(await loadStorybook(bookId), revision.saved)
  }

  // A page may have a pending local draft. Compare storage to the editor's
  // last acknowledged revision, not to unsaved English. The editor independently
  // pins the live page ID, index and text. Do not flush or rewrite the draft.
  async function canCopyStory(ownerId: string, bookId: string, revision: StorybookRevision) {
    try {
      await checkAlbumOwner(ownerId)
      if (!bookId || !revision.saved || !await isCurrentStorybook(bookId, revision)) return false
      await checkAlbumOwner(ownerId)
      return true
    } catch { return false }
  }

  function saveStorybook(bookId: string, book: Storybook, ownerId: string, revision?: StorybookRevision): Promise<void> {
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
  function deleteStorybook(bookId: string, ownerId: string): Promise<void> {
    return enqueue(bookId, async () => {
      await records.write([{ key: storybookKey(bookId), delete: true }], ownerId)
      records.settings.removeItem(storyPageSetting(bookId))
    })
  }


  const characterPrefix = records.prefix + 'character:'

  async function savedCharacters(ownerId: string): Promise<StoryCharacter[]> {
    await checkAlbumOwner(ownerId)
    const rows = await records.entries(characterPrefix)
    await checkAlbumOwner(ownerId)
    return rows.flatMap(({ key, value }) => validCharacter(value) && key === characterPrefix + value.id && value.name.trim()
      ? [value] : []).sort((a, b) => a.name.localeCompare(b.name))
  }

  async function writeCharacter(ownerId: string, person: StoryCharacter, remove = false) {
    if (!validCharacter(person) || !person.name.trim()) throw new Error('Invalid character')
    const { id, name, description, photo } = person
    const key = characterPrefix + id
    await records.write([remove ? { key, delete: true } : { key, value: { id, name, description, photo } }], ownerId)
  }

  const stylePrefix = records.prefix + 'style:'
  async function savedStyles(ownerId: string): Promise<SavedArtStyle[]> {
    await checkAlbumOwner(ownerId)
    const rows = await records.entries(stylePrefix)
    await checkAlbumOwner(ownerId)
    return rows.flatMap(({ key, value }) => validStyle(value) && key === stylePrefix + value.name.trim()
      ? [value] : []).sort((a, b) => a.name.localeCompare(b.name))
  }

  async function writeStyle(ownerId: string, style: SavedArtStyle, remove = false) {
    if (!validStyle(style)) throw new Error('Invalid style')
    const name = style.name.trim()
    const key = stylePrefix + name
    const { artPreset, visualStyle } = style
    await records.write([remove ? { key, delete: true } : { key, value: { name, artPreset, visualStyle } }], ownerId)
  }
  return { records, storybookKey,
    openStorybookPage, listStorybookShelf, listIllustratedBooks, readIllustrationAlbum,
    matchesAlbumPreview, listStorybookAlbums, listStorybooks, loadStorybook,
    createStorybookDraft, isCurrentStorybook, canCopyStory, saveStorybook,
    deleteStorybook, savedCharacters, writeCharacter, savedStyles,
    writeStyle
  }
}

export const companionBooks = bookStore()
export const {
  openStorybookPage, listStorybookShelf, listIllustratedBooks, readIllustrationAlbum,
  matchesAlbumPreview, listStorybookAlbums, listStorybooks, loadStorybook,
  createStorybookDraft, isCurrentStorybook, canCopyStory, saveStorybook,
  deleteStorybook, savedCharacters, writeCharacter, savedStyles,
  writeStyle
} = companionBooks
