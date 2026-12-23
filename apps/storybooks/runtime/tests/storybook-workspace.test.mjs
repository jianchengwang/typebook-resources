import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

function workspaceFunction(name, context) {
  const source = readFileSync(new URL('../components/StorybookWorkspace.vue', import.meta.url), 'utf8').match(/<script setup[^>]*>([\s\S]*?)<\/script>/)[1]
  const ast = ts.createSourceFile('StorybookWorkspace.ts', source, ts.ScriptTarget.ES2022, true)
  const declaration = ast.statements.find(node => ts.isFunctionDeclaration(node) && node.name?.text === name)
  const js = ts.transpileModule(declaration.getText(ast), { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText
  return new Function(...Object.keys(context), `${js}\nreturn ${name};`)(...Object.values(context))
}
const ref = value => ({ value })

test('switching stories waits for the current story to save and retains it on failure', async () => {
  let finish
  const pending = new Promise((_, reject) => { finish = reject })
  const context = {
    busy: ref(false), error: ref(''), activeBookId: ref('old'),
    books: ref([{ id: 'old' }, { id: 'new' }]), editor: ref({ prepareToLeave: () => pending }),
    setActiveBook: id => { context.activeBookId.value = id }
  }
  const event = { target: { value: 'new' } }
  const switching = workspaceFunction('selectBook', context)(event)
  assert.equal(context.activeBookId.value, 'old')
  assert.equal(context.busy.value, true)
  finish(new Error('storage full'))
  await switching
  assert.equal(context.activeBookId.value, 'old')
  assert.equal(event.target.value, 'old')
  assert.match(context.error.value, /Could not save/)
  assert.equal(context.busy.value, false)
})

test('deleting a story waits for its final save and retains other stories', async () => {
  const calls = []
  let finishSave
  const pending = new Promise(resolve => { finishSave = resolve })
  const context = {
    busy: ref(false), error: ref(''), activeBookId: ref('old'), props: { active: true },
    books: ref([{ id: 'old' }, { id: 'another' }]), ownerId: 'owner',
    t: value => value, ElMessageBox: { confirm: async () => calls.push('confirm') },
    editor: ref({ prepareToLeave: () => { calls.push('save'); return pending } }),
    deleteStorybook: async (id, owner) => calls.push(`delete:${id}:${owner}`),
    setActiveBook: id => { context.activeBookId.value = id }
  }
  const deleting = workspaceFunction('removeBook', context)()
  await Promise.resolve()
  assert.deepEqual(calls, ['confirm', 'save'])
  assert.equal(context.activeBookId.value, 'old')
  finishSave()
  await deleting
  assert.deepEqual(calls, ['confirm', 'save', 'delete:old:owner'])
  assert.deepEqual(context.books.value, [{ id: 'another' }])
  assert.equal(context.activeBookId.value, 'another')
})

test('a failed final save never deletes the selected story', async () => {
  const calls = []
  const context = {
    busy: ref(false), error: ref(''), activeBookId: ref('old'), props: { active: true },
    books: ref([{ id: 'old' }]), ownerId: 'owner', t: value => value,
    ElMessageBox: { confirm: async () => {} },
    editor: ref({ prepareToLeave: async () => { throw new Error('storage full') } }),
    deleteStorybook: async () => { calls.push('delete') },
    setActiveBook: () => { calls.push('switch') }
  }
  await workspaceFunction('removeBook', context)()
  assert.equal(context.activeBookId.value, 'old')
  assert.equal(context.books.value.length, 1)
  assert.deepEqual(calls, [])
  assert.match(context.error.value, /Could not remove/)
})
