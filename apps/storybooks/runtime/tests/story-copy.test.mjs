import { records } from '../utils/records.ts'
import test from 'node:test'
import assert from 'node:assert/strict'
import { IDBFactory, IDBKeyRange } from 'fake-indexeddb'
import { initializeLocalDatabase, localDatabase, localProfileSnapshot } from '../../../utils/localDatabase.ts'
import { newStorybook, newStoryPage, storybookKey } from '../utils/storybook.ts'
import { canCopyStory, loadStorybook, saveStorybook, openStorybookPage, storyPageSetting } from '../utils/storybookStorage.ts'
import { storyLines, checkCopy, retryLines, copyLimit } from '../utils/storyCopy.ts'

const edits = (source, typed) => checkCopy({index:0, text:source}, typed).edits
test('selecting repeated English sentences preserves order and positions; rejects empty or oversized sources', () => {
  const lines = storyLines('Go home. Go home. Stay here!')
  assert.deepEqual(lines.map(line => line.index), [0, 1, 2])
  assert.deepEqual(retryLines(lines.map((line, index) => checkCopy(line, index === 1 ? line.text : 'Stop.'))), [lines[0], lines[2]])
  for (const text of [' ', '中文。', '123', 'A'.repeat(copyLimit + 1)]) assert.deepEqual(storyLines(text), [])
  assert.throws(() => edits('Hello.', '  '))
  assert.throws(() => edits('Hello.', 'X'.repeat(copyLimit + 1)))
})
test('visible-copy grading aligns additions, omissions, capitals and punctuation instead of cascading errors', () => {
  assert.deepEqual(edits('I pack a bag.', 'I pack bag!'), [{expected:'a', typed:''}, {expected:'.', typed:'!'}])
  assert.deepEqual(edits('Go home.', 'go right home.'), [{expected:'Go', typed:'go'}, {expected:'', typed:'right'}])
  assert.deepEqual(edits('Look here!', 'Look here!!'), [{expected:'', typed:'!'}])
  assert.deepEqual(edits('“It’s a café.”', '"It\'s   a cafe\u0301."'), [])
  assert.deepEqual(edits('I go.', 'I GO'), [{expected:'go', typed:'GO'}, {expected:'.', typed:''}])
})
test('typing is read-only against the editor revision; stale/deleted books and broken deep links never advance pages', async () => {
  globalThis.indexedDB = new IDBFactory()
  globalThis.IDBKeyRange = IDBKeyRange
  await initializeLocalDatabase()
  const owner = localProfileSnapshot().id, db = localDatabase(), id = 'test-story'
  const book = newStorybook()
  book.pages.push({...newStoryPage(),text:'A second page.'})
  const revision = {saved:null}
  await saveStorybook(id, book, owner, revision)
  assert.equal(await openStorybookPage(id, book.pages[1].id), true)
  assert.equal(await canCopyStory(owner,id,revision), true)
  assert.equal(await canCopyStory('other',id,revision), false)
  assert.equal(await canCopyStory(owner,id,{saved:null}), false)
  assert.equal(await openStorybookPage(id,'missing'), false)
  assert.equal(records.settings.getItem(storyPageSetting(id)), book.pages[1].id)
  book.pages[1].text = 'Local draft.'
  assert.equal(await canCopyStory(owner,id,revision), true)
  assert.equal((await loadStorybook(id)).pages[1].text, 'A second page.')
  await saveStorybook(id, book, owner)
  assert.equal(await canCopyStory(owner,id,revision), false)
  await db.write([{key:storybookKey(id),delete:true}],owner)
  assert.equal(await canCopyStory(owner,id,revision), false)
  assert.equal(await openStorybookPage(id,book.pages[0].id), false)
  revision.saved = null
  await saveStorybook(id,book,owner,revision)
  await db.write([{key:'profile',value:{...localProfileSnapshot(),id:'another'}}],owner)
  assert.equal(await canCopyStory(owner,id,revision), false)
  assert.equal(await openStorybookPage(id,book.pages[0].id), false)
  assert.equal(records.settings.getItem(storyPageSetting(id)), book.pages[1].id)
})
