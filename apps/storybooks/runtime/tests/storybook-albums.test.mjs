import { records } from '../utils/records.ts'
import test from 'node:test'
import assert from 'node:assert/strict'
import { IDBFactory, IDBKeyRange } from 'fake-indexeddb'
import { initializeLocalDatabase, localDatabase, localProfileSnapshot } from '../../../utils/localDatabase.ts'
import { saveGeneratedImages, listGallery } from '../../../utils/localGallery.ts'
import { newStorybook, newStoryPage, storybookKey } from '../utils/storybook.ts'
import { activeStorybookKey, deleteStorybook, isCurrentStorybook, loadStorybook, StorybookConflict, listStorybookAlbums, listStorybookShelf, openStorybookPage, saveStorybook, storyPageSetting } from '../utils/storybookStorage.ts'

const png = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a5q0AAAAASUVORK5CYII='
const gif = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='

test('albums reflect saved page order, covers and removal while independent legacy images survive', async () => {
  globalThis.indexedDB = new IDBFactory()
  globalThis.IDBKeyRange = IDBKeyRange
  await initializeLocalDatabase()
  const ownerId = localProfileSnapshot().id
  const [legacy] = await saveGeneratedImages({ images: [png], prompt: 'Legacy illustration', model: '', source: 'whiteboard', ownerId })
  const book = newStorybook()
  book.title = 'A harbor at dusk'
  const arrival = { ...newStoryPage(), image: png }
  const dusk = { ...newStoryPage(), image: gif }
  book.pages.push(arrival, dusk)
  await saveStorybook('plain', newStorybook(), ownerId)
  await localDatabase().write([{ key: storybookKey('damaged'), value: { pages: [{}] } }], ownerId)
  const pendingSave = saveStorybook('former-board', book, ownerId)
  assert.deepEqual(await listStorybookAlbums(), [{ id: 'former-board', title: book.title, pages: [
    { id: arrival.id, number: 2, image: png }, { id: dusk.id, number: 3, image: gif }
  ] }])
  const shelf = await listStorybookShelf()
  assert.deepEqual(shelf.map(card => card.id).sort(), ['former-board', 'plain'])
  assert.equal(shelf.find(card => card.id === 'plain').cover, '')
  assert.equal(shelf.find(card => card.id === 'former-board').cover, png)
  assert.equal(shelf.find(card => card.id === 'former-board').count, 3)
  await pendingSave
  book.pages = [dusk, book.pages[0], arrival]
  await saveStorybook('former-board', book, ownerId)
  assert.deepEqual((await listStorybookAlbums())[0].pages.map(page => [page.number, page.image]), [[1, gif], [3, png]])
  await openStorybookPage('former-board', arrival.id)
  assert.equal(records.settings.getItem(activeStorybookKey), 'former-board')
  assert.equal((await listStorybookShelf())[0].page, 3)
  assert.equal(records.settings.getItem(storyPageSetting('former-board')), arrival.id)
  await openStorybookPage('missing', dusk.id)
  assert.equal(records.settings.getItem(activeStorybookKey), 'former-board')
  book.pages = [dusk]
  await saveStorybook('former-board', book, ownerId)
  assert.deepEqual((await listStorybookAlbums())[0].pages, [{ id: dusk.id, number: 1, image: gif }])
  await deleteStorybook('former-board', ownerId)
  assert.deepEqual(await listStorybookAlbums(), [])
  assert.equal(records.settings.getItem(storyPageSetting('former-board')), null)
  assert.deepEqual((await listGallery()).images, [legacy])
})

test('album destination rejects edits and deletion between preview and save, including retries', async () => {
  globalThis.indexedDB = new IDBFactory()
  globalThis.IDBKeyRange = IDBKeyRange
  await initializeLocalDatabase()
  const owner = localProfileSnapshot().id
  const draft = newStorybook()
  const revision = { saved: null }
  const first = saveStorybook('target', draft, owner, revision)
  draft.pages[0].translationZh = '原稿'
  await Promise.all([first, saveStorybook('target', draft, owner, revision)])
  assert.equal(await isCurrentStorybook('target', revision), true)
  const newer = structuredClone(draft)
  newer.pages[0].translationZh = '手写修订'
  await saveStorybook('target', newer, owner)
  draft.pages[0].image = png
  draft.pages[0].illustrationOrigin = { bookId: 'source', title: 'Lake', pageId: 'one', number: 1 }
  assert.equal(await isCurrentStorybook('target', revision), false)
  for (let attempt = 0; attempt < 2; attempt++) {
    await assert.rejects(saveStorybook('target', draft, owner, revision), StorybookConflict)
    assert.deepEqual(await loadStorybook('target'), newer)
  }
  await deleteStorybook('target', owner)
  await assert.rejects(saveStorybook('target', draft, owner, revision), StorybookConflict)
  assert.equal(await loadStorybook('target'), null)
})

test('album previews require an active owner, exact source page, title, order and image', async () => {
  const { listIllustratedBooks, matchesAlbumPreview, readIllustrationAlbum } = await import('../utils/storybookStorage.ts')
  const { validateStorybook } = await import('../utils/storybook.ts')
  const { exportLocalData, importLocalData, clearLocalData } = await import('../../../utils/localDatabase.ts')
  globalThis.indexedDB = new IDBFactory()
  globalThis.IDBKeyRange = IDBKeyRange
  await initializeLocalDatabase()
  const owner = localProfileSnapshot().id
  const book = newStorybook()
  const page = { ...newStoryPage(), text: 'At the lake.', image: png }
  book.title = 'Lake'; book.pages.push(page)
  const origin = { bookId: 'lake', title: book.title, pageId: page.id, number: 2 }
  const target = newStorybook()
  Object.assign(target.pages[0], { text: 'The water is still.', translationZh: '水面很平静。', image: png, illustrationOrigin: origin })
  await saveStorybook('copy', target, owner)
  await saveStorybook('lake', book, owner)
  assert.deepEqual(await listIllustratedBooks(owner, 'copy'), [{ id: 'lake', title: 'Lake' }])
  assert.deepEqual((await readIllustrationAlbum(owner, 'lake')).pages, [{ id: page.id, number: 2, image: png }])
  await assert.rejects(listIllustratedBooks('other', 'copy'), /Local data changed/)
  await assert.rejects(matchesAlbumPreview('other', origin, png), /Local data changed/)
  assert.equal(await matchesAlbumPreview(owner, origin, png), true)
  assert.equal(await matchesAlbumPreview(owner, origin, gif), false)
  assert.equal(await matchesAlbumPreview(owner, { ...origin, title: 'Not Lake' }, png), false)
  assert.equal(await matchesAlbumPreview(owner, { ...origin, pageId: book.pages[0].id }, png), false)
  book.pages.reverse()
  await saveStorybook('lake', book, owner)
  assert.equal(await matchesAlbumPreview(owner, origin, png), false)
  await deleteStorybook('lake', owner)
  await assert.rejects(matchesAlbumPreview(owner, origin, png))
  const backup = await exportLocalData()
  await clearLocalData()
  await importLocalData(backup)
  assert.deepEqual(await loadStorybook('copy'), target)
  for (const invalid of [null, { ...origin, number: 21 }, { ...origin, number: 0 }, { ...origin, title: [] }, { ...origin, pageId: '' }]) {
    assert.equal(validateStorybook({ ...target, pages: [{ ...target.pages[0], illustrationOrigin: invalid }] }), false)
  }
  assert.equal(validateStorybook({ ...target, pages: [{ ...target.pages[0], image: '' }] }), false)
})
