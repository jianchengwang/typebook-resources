import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

const ref = value => ({ value })
const storyPage = (id, text, image = '', illustrationPrompt = '') => ({ id, text, image, illustrationPrompt })

function illustrationHarness(pages, generateImages) {
  const context = {
    book: ref({ pages }), busyKind: ref(''), notice: ref(''), imageResult: ref(null),
    imageProgress: ref({ current: 0, total: 0, finished: 0, generated: 0, failed: 0 }),
    props: { imageGenerationAvailable: true }, generateImages,
    storyIllustrationPrompt: (_, page) => page.id,
    readStoryArt: async value => { if (!value?.startsWith('data:image/')) throw Error('Invalid image'); return value }
  }
  context.busy = { get value() { return !!context.busyKind.value } }
  context.pagesNeedingIllustration = { get value() {
    return context.book.value.pages.filter(page => !page.image && (page.text.trim() || page.illustrationPrompt.trim()))
  } }
  const source = readFileSync(new URL('../components/StorybookEditor.vue', import.meta.url), 'utf8').match(/<script setup[^>]*>([\s\S]*?)<\/script>/)[1]
  const ast = ts.createSourceFile('StorybookEditor.ts', source, ts.ScriptTarget.ES2022, true)
  const names = ['generateForPage', 'illustrateMissing', 'cancelGeneration']
  const declarations = ast.statements.filter(node => ts.isFunctionDeclaration(node) && names.includes(node.name?.text))
  const js = ts.transpileModule(`let controller = null;\n${declarations.map(node => node.getText(ast)).join('\n')}`, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText
  const actions = new Function(...Object.keys(context), `${js}\nreturn { illustrateMissing, cancelGeneration }`)(...Object.values(context))
  return { context, ...actions }
}

const image = name => ({ images: [`data:image/png;base64,${name}`] })

test('batch generation keeps existing images, reports partial failures and retries only missing pages', async () => {
  const pages = [storyPage('existing', 'Already illustrated', 'data:image/png;base64,original'), storyPage('first', 'First'), storyPage('failed', 'Second'), storyPage('scene', '', '', 'A scene'), storyPage('blank', '')]
  const calls = []
  let failOnce = true
  const { context, illustrateMissing } = illustrationHarness(pages, async ({ prompt }) => {
    calls.push(prompt)
    if (prompt === 'failed' && failOnce) { failOnce = false; throw new Error('provider failure') }
    return image(prompt)
  })
  await illustrateMissing()
  assert.deepEqual(calls, ['first', 'failed', 'scene'])
  assert.equal(pages[0].image, 'data:image/png;base64,original')
  assert.equal(pages[1].image, 'data:image/png;base64,first')
  assert.equal(pages[2].image, '')
  assert.equal(pages[3].image, 'data:image/png;base64,scene')
  assert.deepEqual(context.imageProgress.value, { current: 3, total: 3, finished: 3, generated: 2, failed: 1 })
  assert.deepEqual(context.imageResult.value, { generated: 2, failed: 1, stopped: false })
  await illustrateMissing()
  assert.deepEqual(calls, ['first', 'failed', 'scene', 'failed'])
  assert.equal(pages[2].image, 'data:image/png;base64,failed')
  assert.deepEqual(context.imageResult.value, { generated: 1, failed: 0, stopped: false })
  await illustrateMissing()
  assert.equal(calls.length, 4)
})

test('stopping preserves completed pages and an old response cannot overwrite a new batch', async () => {
  const pages = [storyPage('first', 'First'), storyPage('second', 'Second'), storyPage('third', 'Third')]
  let startSecond, finishOld
  const secondStarted = new Promise(resolve => { startSecond = resolve })
  const oldResponse = new Promise(resolve => { finishOld = resolve })
  const calls = []
  const { context, illustrateMissing, cancelGeneration } = illustrationHarness(pages, async ({ prompt, signal }) => {
    calls.push({ prompt, signal })
    if (prompt === 'second' && calls.filter(call => call.prompt === 'second').length === 1) { startSecond(); return oldResponse }
    return image(prompt)
  })
  const oldBatch = illustrateMissing()
  await secondStarted
  assert.deepEqual(context.imageProgress.value, { current: 2, total: 3, finished: 1, generated: 1, failed: 0 })
  cancelGeneration()
  assert.equal(calls[1].signal.aborted, true)
  assert.equal(context.busyKind.value, '')
  assert.deepEqual(context.imageResult.value, { generated: 1, failed: 0, stopped: true })
  await illustrateMissing()
  assert.deepEqual(context.imageResult.value, { generated: 2, failed: 0, stopped: false })
  finishOld(image('stale'))
  await oldBatch
  assert.deepEqual(calls.map(call => call.prompt), ['first', 'second', 'second', 'third'])
  assert.equal(pages[1].image, 'data:image/png;base64,second')
  assert.deepEqual(context.imageProgress.value, { current: 2, total: 2, finished: 2, generated: 2, failed: 0 })
  assert.deepEqual(context.imageResult.value, { generated: 2, failed: 0, stopped: false })
})

test('a batch does not replace images added while it is running', async () => {
  const pages = [storyPage('first', 'First'), storyPage('second', 'Second'), storyPage('third', 'Third')]
  let startFirst, finishFirst
  const firstStarted = new Promise(resolve => { startFirst = resolve })
  const response = new Promise(resolve => { finishFirst = resolve })
  const calls = []
  const { context, illustrateMissing } = illustrationHarness(pages, async ({ prompt }) => {
    calls.push(prompt); startFirst(); return response
  })
  const pending = illustrateMissing()
  await firstStarted
  pages[0].image = 'data:image/png;base64,uploaded'
  pages[1].image = 'data:image/png;base64,selected'
  pages[2].text = ''
  finishFirst(image('generated'))
  await pending
  assert.deepEqual(calls, ['first'])
  assert.equal(pages[0].image, 'data:image/png;base64,uploaded')
  assert.equal(pages[1].image, 'data:image/png;base64,selected')
  assert.equal(pages[2].image, '')
  assert.deepEqual(context.imageResult.value, { generated: 0, failed: 0, stopped: false })
})
