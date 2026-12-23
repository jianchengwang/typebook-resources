import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { IDBFactory, IDBKeyRange } from 'fake-indexeddb'
import { buildStorybookMessages, newStorybook, parseStorybookResponse, storyIllustrationPrompt, storybookKey, validateStorybook } from '../utils/storybook.ts'
import { messages } from '../../../i18n/messages.ts'
import '../../../i18n/index.ts'

const story = {
  title: 'The Little Fox', visualStyle: 'A small red fox in blue rain boots, watercolor.',
  pages: [
    { text: 'A little fox found a seed.', illustrationPrompt: 'A fox discovers a seed under a tree.' },
    { text: 'The seed grew into a tree.', illustrationPrompt: 'The fox watches a green tree grow.' }
  ]
}

test('story generation requires a complete ordered response and preserves scene descriptions', () => {
  const parsed = parseStorybookResponse(`\`\`\`json\n${JSON.stringify(story)}\n\`\`\``, 2)
  assert.equal(parsed.title, story.title)
  assert.deepEqual(parsed.pages.map(page => page.text), story.pages.map(page => page.text))
  assert.notEqual(parsed.pages[0].id, parsed.pages[1].id)
  assert.match(storyIllustrationPrompt(parsed, parsed.pages[1]), /red fox in blue rain boots/)
  assert.match(storyIllustrationPrompt(parsed, parsed.pages[1]), /green tree grow/)
  assert.throws(() => parseStorybookResponse(JSON.stringify(story), 4), /incomplete/)
  assert.throws(() => parseStorybookResponse({ choices: [{ finish_reason: 'length', message: { content: JSON.stringify(story) } }] }, 2), /incomplete/)
  assert.throws(() => parseStorybookResponse(JSON.stringify({ ...story, pages: [{ text: 'Missing art' }] }), 1), /invalid/)
  assert.throws(() => parseStorybookResponse('some prose before JSON', 2), /invalid/)
  assert.match(buildStorybookMessages('A fox on the moon', 4)[0].content, /exactly 4 pages/)
  assert.throws(() => buildStorybookMessages('topic', 40), /Invalid/)
})

test('saved books reject broken or unembedded images without replacing the original data', () => {
  const book = newStorybook()
  book.pages[0].text = 'Hello, fox.'
  assert.equal(validateStorybook(book), true)
  assert.equal(validateStorybook({ ...book, pages: [{ ...book.pages[0], image: 'https://example.test/image.png' }] }), false)
  assert.equal(validateStorybook({ ...book, pages: [{ ...book.pages[0], image: 'data:image/png;base64,Ym9ndXM=' }] }), false)
  assert.equal(validateStorybook({ ...book, pages: [book.pages[0], book.pages[0]] }), false)
})

test('legacy books use landscape composition and portrait books reserve art above a text panel', () => {
  const book = newStorybook()
  assert.match(storyIllustrationPrompt(book, book.pages[0]), /landscape 16:9/)
  assert.match(storyIllustrationPrompt(book, book.pages[0]), /lower quarter/)
  assert.match(buildStorybookMessages('A lighthouse', 4)[0].content, /landscape 16:9/)
  book.orientation = 'portrait'
  assert.ok(validateStorybook(book))
  assert.match(storyIllustrationPrompt(book, book.pages[0]), /4:5 vertical/)
  assert.match(storyIllustrationPrompt(book, book.pages[0]), /separate story-text panel/)
  assert.match(buildStorybookMessages('A lighthouse', 4, 'portrait')[0].content, /4:5 vertical/)
  assert.doesNotMatch(buildStorybookMessages('A lighthouse', 4)[0].content, /4:5 vertical/)
  assert.equal(validateStorybook({ ...book, orientation: 'diagonal' }), false)
})

test('storybook saves and deletes are ordered and included in a local backup', async () => {
  globalThis.indexedDB = new IDBFactory()
  globalThis.IDBKeyRange = IDBKeyRange
  const { initializeLocalDatabase, localProfileSnapshot, localDatabase, exportLocalData, registerLocalDataFlusher, importLocalData, clearLocalData } = await import('../../../utils/localDatabase.ts')
  const { loadStorybook, listStorybooks, saveStorybook, deleteStorybook } = await import('../utils/storybookStorage.ts')
  await initializeLocalDatabase()
  const owner = localProfileSnapshot().id
  const book = newStorybook(); book.title = 'A story'; book.pages[0].text = 'The first page.'
  book.pages[0].translationZh = '第一页。'
  book.readingMode = 'bilingual'
  book.subtitleMode = 'english'
  assert.equal(validateStorybook({ ...book, subtitleMode: null }), false)
  assert.equal(validateStorybook({ ...book, pages: [{ ...book.pages[0], translationZh: {} }] }), false)
  const older = newStorybook(); older.title = 'Old whiteboard story'
  const orphaned = newStorybook(); orphaned.title = 'Story from a removed board'
  await saveStorybook('default', older, owner)
  await saveStorybook('former-board', orphaned, owner)
  await localDatabase().write([{ key: storybookKey('damaged'), value: null }], owner)
  let flushCalled = false
  const unregister = registerLocalDataFlusher(async () => { flushCalled = true; await saveStorybook('board-2', book, owner) })
  const { savedCharacters, writeCharacter } = await import('../utils/storybookStorage.ts')
  const person = { id: 'kid', name: 'Ann', description: 'red coat', photo: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a5q0AAAAASUVORK5CYII=' }
  await writeCharacter(owner, person)
  const copy = (await savedCharacters(owner))[0]
  copy.description = 'blue coat'
  assert.deepEqual(await savedCharacters(owner), [person])
  await assert.rejects(writeCharacter('other', person, true))
  await assert.rejects(writeCharacter(owner, { ...person, photo: 'https://example.org/photo' }))
  const { savedStyles, writeStyle } = await import('../utils/storybookStorage.ts')
  const style = { name: 'Rain', visualStyle: 'soft blue', artPreset: 'Watercolor' }
  await writeStyle(owner, { ...style, characters: [person] })
  assert.deepEqual(await savedStyles(owner), [style])
  await assert.rejects(writeStyle('wrong-owner', style, true))
  await assert.rejects(writeStyle(owner, { ...style, artPreset: 'unknown' }))
  const backup = await exportLocalData()
  assert.deepEqual(backup.entries.find(e => e.key === 'entity:app-data:companion:style:Rain').value, style)
  await writeStyle(owner, { name: 'Rain', visualStyle: 'gray sky' })
  assert.equal((await savedStyles(owner))[0].artPreset, undefined)
  await writeStyle(owner, style, true)
  assert.deepEqual(await savedStyles(owner), [])
  assert.deepEqual(backup.entries.find(e => e.key === 'entity:app-data:companion:character:kid').value, person)
  await writeCharacter(owner, person, true)
  assert.deepEqual(await savedCharacters(owner), [])
  assert.equal(copy.name, 'Ann')
  unregister()
  assert.equal(flushCalled, true)
  assert.equal(backup.entries.find(entry => entry.key === storybookKey('board-2')).value.title, 'A story')
  assert.deepEqual(await listStorybooks(), [
    { id: 'board-2', title: 'A story' }, { id: 'damaged', title: '' },
    { id: 'default', title: 'Old whiteboard story' }, { id: 'former-board', title: 'Story from a removed board' }
  ])
  await assert.rejects(loadStorybook('damaged'), /could not be loaded/)
  await assert.rejects(deleteStorybook('default', 'wrong-owner'), /Local data changed/)
  assert.equal((await loadStorybook('default')).title, 'Old whiteboard story')
  await clearLocalData()
  await importLocalData(backup)
  assert.deepEqual(await loadStorybook('board-2'), book)
  assert.deepEqual(await loadStorybook('default'), older)
  assert.equal((await loadStorybook('former-board')).title, 'Story from a removed board')
  await assert.rejects(loadStorybook('damaged'), /could not be loaded/)
  const pending = saveStorybook('board-2', book, owner)
  const deleted = deleteStorybook('board-2', owner)
  await Promise.all([pending, deleted])
  assert.equal(await localDatabase().get(storybookKey('board-2')), null)
})

test('storybook controls have Chinese and Japanese translations', () => {
  const sources = ['StorybookEditor.vue', 'StorybookWorkspace.vue', 'StorybookVideoExport.vue', 'StorybookSpread.vue', 'StorybookSubtitlePreview.vue'].map(file => readFileSync(new URL(`../components/${file}`, import.meta.url), 'utf8'))
  const keys = new Set(sources.flatMap(source => [...source.matchAll(/\bt\((['"])(.*?)\1/g)].map(match => match[2])))
  for (const locale of ['zh-CN', 'ja']) for (const key of keys) assert.ok(messages[locale][key]?.trim(), `${locale} missing ${key}`)
})

test('conversation ideas survive draft validation and reach the writing model intact', () => {
  const idea = '狐狸找到了一张地图。\n\n' + 'The fox followed the river. '.repeat(45).trimEnd()
  const book = { ...newStorybook(), idea }
  assert.equal(validateStorybook(JSON.parse(JSON.stringify(book))), true)
  assert.equal(validateStorybook({ ...book, idea: [] }), false)
  assert.ok(buildStorybookMessages(idea, 4)[1].content.includes(idea))
})

test('cast photos stay out of writing and follow scene names or explicit page choices', async () => {
  const { pageCharacters } = await import('../utils/storybook.ts')
  const photo = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a5q0AAAAASUVORK5CYII='
  const characters = ['Ann', '爸爸'].map((name, i) => ({ id: String(i), name, description: 'blue hat', photo }))
  const book = { ...newStorybook(), characters }
  const page = book.pages[0]
  page.text = 'Ann runs'
  page.illustrationPrompt = '爸爸 and Annie'
  assert.equal(validateStorybook(book), true)
  assert.deepEqual(pageCharacters(book, page), [characters[1]])
  const messages = JSON.stringify(buildStorybookMessages('trip', 2, undefined, characters))
  assert.ok(messages.includes('爸爸') && !messages.includes(photo))
  page.illustrationPrompt = ''
  assert.deepEqual(pageCharacters(book, page), [characters[0]])
  page.characterIds = ['1', '0']
  assert.match(storyIllustrationPrompt(book, page), /Reference 1: Ann.*\nReference 2: 爸爸/)
  assert.match(storyIllustrationPrompt(book, page), /cartoon in the chosen style, preserving age, facial features and hairstyle/)
  page.characterIds = []
  assert.doesNotMatch(storyIllustrationPrompt(book, page), /cartoon in the chosen style/)
  assert.deepEqual(pageCharacters(book, page), [])
  page.characterIds = ['missing']
  assert.equal(validateStorybook(book), false)
  delete page.characterIds
  characters[0].photo = 'https://example.org/photo.jpg'
  assert.equal(validateStorybook(book), false)
})

test('style presets work without photos and keep custom details', () => {
  const book = newStorybook()
  book.visualStyle = 'A purple scarf'
  for (const artPreset of ['Watercolor', 'Hand-drawn fairy tale', '3D cartoon']) {
    book.artPreset = artPreset
    assert.equal(validateStorybook(book), true)
    const prompt = storyIllustrationPrompt(book, book.pages[0])
    assert.match(prompt, /Primary art direction for the whole book: .{90}/)
    assert.match(prompt, /A purple scarf/)
  }
  assert.equal(validateStorybook({ ...book, artPreset: 'constructor' }), false)
  delete book.artPreset
  assert.doesNotMatch(storyIllustrationPrompt(book, book.pages[0]), /Primary art direction/)
})
