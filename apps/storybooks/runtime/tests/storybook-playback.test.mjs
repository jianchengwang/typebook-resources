import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'
import { storyNarrationParts } from '../utils/storybookStudy.ts'
import { prepareSpokenText } from '../../../utils/spokenText.ts'
import { splitSpeechText } from '../../../utils/speechText.ts'

function playbackHarness(context) {
  const source = readFileSync(new URL('../components/StorybookEditor.vue', import.meta.url), 'utf8').match(/<script setup[^>]*>([\s\S]*?)<\/script>/)[1]
  const ast = ts.createSourceFile('StorybookEditor.ts', source, ts.ScriptTarget.ES2022, true)
  const declarations = ast.statements.filter(node => ts.isFunctionDeclaration(node) && ['playStory', 'stopPlayback'].includes(node.name?.text))
  const js = ts.transpileModule(`let playVersion = 0;\n${declarations.map(node => node.getText(ast)).join('\n')}`, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText
  return new Function(...Object.keys(context), `${js}\nreturn { playStory, stopPlayback }`)(...Object.values(context))
}
const ref = value => ({ value })

test('continuous reading advances in page order after each narration ends', async () => {
  let finishFirst
  const firstFinished = new Promise(resolve => { finishFirst = resolve })
  const spoken = []
  const context = {
    book: ref({ pages: [{ text: 'Earlier page' }, { text: 'First page' }, { text: '' }, { text: 'Last page' }] }),
    activeIndex: ref(1), reading: ref(false), playing: ref(false),
    playback: {
      isSpeaking: ref(false), isPlaybackActive: ref(false), error: ref(''),
      stopSpeaking: async () => {},
      toggleSpeak: async text => { spoken.push(text); if (text === 'First page') await firstFinished }
    }
  }
  const { playStory } = playbackHarness(context)
  const pending = playStory()
  assert.equal(context.reading.value, true)
  assert.deepEqual(spoken, ['First page'])
  assert.equal(context.activeIndex.value, 1)
  finishFirst()
  await pending
  assert.deepEqual(spoken, ['First page', 'Last page'])
  assert.equal(context.activeIndex.value, 3)
  assert.equal(context.playing.value, false)
})

test('stopping while previous audio is shutting down prevents a new story playback', async () => {
  let finishStopping
  const previousStopping = new Promise(resolve => { finishStopping = resolve })
  let stopCalls = 0
  const spoken = []
  const context = {
    book: ref({ pages: [{ text: 'Do not play' }] }), activeIndex: ref(0), reading: ref(false), playing: ref(false),
    playback: {
      isSpeaking: ref(true), isPlaybackActive: ref(false), error: ref(''),
      stopSpeaking: () => ++stopCalls === 1 ? previousStopping : Promise.resolve(),
      toggleSpeak: async text => { spoken.push(text) }
    }
  }
  const { playStory, stopPlayback } = playbackHarness(context)
  const pending = playStory()
  assert.equal(context.playing.value, true)
  stopPlayback()
  finishStopping()
  await pending
  assert.deepEqual(spoken, [])
  assert.equal(context.playing.value, false)
})

test('read-along maps repeated dialogue and long sentences to audio indices without changing the page', () => {
  const long = 'A fox ' + 'walked slowly '.repeat(32) + 'home.'
  const source = `  Dr. Green said, “Hello!”  “Hello!”\n\n${long}\n中文。`
  const parts = storyNarrationParts(source)
  assert.equal(parts.map(part => part.text).join(''), source)
  const chunks = splitSpeechText(prepareSpokenText(source, { preserveLineBreaks: true }).text, true)
  const highlighted = chunks.map((_, index) => parts.filter(part => part.firstChunk <= index && part.lastChunk >= index))
  assert(highlighted.every(matches => matches.length === 1))
  assert.equal(highlighted[0][0].text, 'Dr. Green said, “Hello!”')
  assert.equal(highlighted[1][0].text, '“Hello!”')
  assert.equal(chunks.length, 3)
  assert(highlighted.slice(2).every(matches => matches[0].text === long))
  assert.deepEqual(storyNarrationParts('中文。'), [{ text: '中文。', firstChunk: -1, lastChunk: -1 }])
})

test('story headings, repeated dialogue and initials never share a highlight across paragraphs', () => {
  const source = '  Dawn\r\n  \r\nDr. Green rose.\n\nScene A.\n“Hello!”\n“Hello!”\n\n中文。'
  const parts = storyNarrationParts(source)
  assert.equal(parts.map(part => part.text).join(''), source)
  const spoken = prepareSpokenText(source, { preserveLineBreaks: true })
  const chunks = splitSpeechText(spoken.text, true)
  assert.deepEqual(chunks, ['Dawn', 'Dr. Green rose.', 'Scene A.', '“Hello!”', '“Hello!”'])
  for (const [index, sentence] of chunks.entries()) {
    const active = parts.filter(part => part.firstChunk <= index && part.lastChunk >= index)
    assert.deepEqual(active.map(part => part.text), [sentence])
  }
  assert.equal(prepareSpokenText(source).text, 'Dawn Dr. Green rose. Scene A. “Hello!” “Hello!”')
})
