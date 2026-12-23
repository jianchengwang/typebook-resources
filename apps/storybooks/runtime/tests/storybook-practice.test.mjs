import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'
import { IDBFactory, IDBKeyRange } from 'fake-indexeddb'
import { storySentences, storyWords, studyAnswerMatches } from '../utils/storybookStudy.ts'

test('story practice makes readable sentences and unique words from the current page', () => {
  assert.deepEqual(storySentences('The fox is here. Where is the key?\nLet’s look!'), ['The fox is here.', 'Where is the key?', 'Let’s look!'])
  assert.deepEqual(storySentences('   '), [])
  assert.deepEqual(storyWords('Fox, fox! A fox’s friend is a FRIEND.'), ['Fox', 'A', 'fox’s', 'friend', 'is'])
})

test('dictation ignores punctuation and case but still checks word order and spelling', () => {
  assert.equal(studyAnswerMatches('  THE fox found a key ', 'The fox found a key!'), true)
  assert.equal(studyAnswerMatches('Dont go', 'Don’t go.'), true)
  assert.equal(studyAnswerMatches('fox the found a key', 'The fox found a key!'), false)
  assert.equal(studyAnswerMatches('The fox found a cat', 'The fox found a key!'), false)
  assert.equal(studyAnswerMatches('', 'Hello.'), false)
})

function saveHarness(save) {
  const ref = value => ({ value })
  const ctx = {
    selectedWords: ref(['fox', 'key', 'forest']), saving: ref(false), saveError: ref(false), saveMessage: ref(''), savedCount: ref(0),
    props: { text: 'The fox found a key in the forest.', bookTitle: 'A Story', ownerId: 'owner', active: true },
    learningCollectionsApi: { save }
  }
  const source = readFileSync(new URL('../components/StorybookPractice.vue', import.meta.url), 'utf8').match(/<script setup[^>]*>([\s\S]*?)<\/script>/)[1]
  const ast = ts.createSourceFile('StorybookPractice.ts', source, ts.ScriptTarget.ES2022, true)
  const declaration = ast.statements.find(node => ts.isFunctionDeclaration(node) && node.name?.text === 'saveWords')
  const js = ts.transpileModule(`let saveVersion = 0; ${declaration.getText(ast)}`, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText
  return { ctx, saveWords: new Function(...Object.keys(ctx), `${js}; return saveWords`)(...Object.values(ctx)) }
}

test('selected words use the existing saved collection and a retry keeps partial successes', async () => {
  const stored = new Set(), calls = []
  let fail = true
  const { ctx, saveWords } = saveHarness(async (owner, target, item) => {
    calls.push([owner, target, item])
    if (item.text === 'key' && fail) { fail = false; throw new Error('storage unavailable') }
    const duplicate = stored.has(item.text); stored.add(item.text)
    return { duplicate }
  })
  await saveWords()
  assert.equal(ctx.saveError.value, true)
  assert.deepEqual([...stored], ['fox'])
  await saveWords()
  assert.deepEqual([...stored], ['fox', 'key', 'forest'])
  assert.equal(ctx.savedCount.value, 2)
  assert.equal(ctx.saveError.value, false)
  assert.equal(ctx.saving.value, false)
  assert.ok(calls.every(([owner, target, item]) => owner === 'owner' && target === 'default' && item.kind === 'word' && item.context === ctx.props.text && item.source.title === 'A Story'))
})

test('stopping study does not start further word saves', async () => {
  let finish, started
  const pending = new Promise(resolve => { finish = resolve })
  const began = new Promise(resolve => { started = resolve })
  const words = []
  const { ctx, saveWords } = saveHarness(async (_owner, _target, item) => { words.push(item.text); started(); await pending; return { duplicate: false } })
  const saving = saveWords()
  await began
  ctx.props.active = false
  finish()
  await saving
  assert.deepEqual(words, ['fox'])
})

test('saving a word rejects writes after the local profile has changed', async () => {
  globalThis.indexedDB = new IDBFactory(); globalThis.IDBKeyRange = IDBKeyRange
  const { localDatabase } = await import('../../../utils/localDatabase.ts')
  const { localRepository } = await import('../../../utils/localRepository.ts')
  const db = localDatabase(), original = await db.ensureProfile()
  await db.write([{ key: 'profile', value: { ...original, id: 'replacement-profile' } }])
  await assert.rejects(() => localRepository.saveLearning('default', { text: 'fox', kind: 'word' }, original.id), /Local data changed/)
  assert.deepEqual(await db.entries('saved:'), [])
})
