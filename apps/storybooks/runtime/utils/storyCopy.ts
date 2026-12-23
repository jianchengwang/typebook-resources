import { storySentences } from './storybookStudy.ts'

// The editor caps a page at 1,200 UTF-16 units. Never use the answer in a
// stored practice record, and keep comparison work bounded for pasted text.
export const copyLimit = 1200
export function storyLines(source: string) {
  if (source.length > copyLimit) return []
  return storySentences(source).map((text, index) => ({ text, index }))
}
export type StoryLine = ReturnType<typeof storyLines>[number]
export interface CopyEdit { expected: string; typed: string }
export interface CopyResult { line: StoryLine; answer: string; edits: CopyEdit[] }

// Match typography from mobile keyboards to straight quotes, but unlike
// dictation, preserve letter case and every punctuation mark.
const canonical = (s: string) => s.normalize('NFC').replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
const tokens = (s: string) => canonical(s).match(/[\p{L}\p{M}\p{N}]+(?:[-'][\p{L}\p{M}\p{N}]+)*|\S/gu) ?? []

// Minimum edit alignment avoids flagging every word after a single omission.
// A capital change is closer than another word. Prefer replacing punctuation
// with punctuation rather than pairing the missing period with a misspelling.
export function checkCopy(line: StoryLine, answer: string): CopyResult {
  if (!line.text.trim() || !answer.trim() || line.text.length > copyLimit || answer.length > copyLimit) {
    throw new Error('Invalid story answer')
  }
  const source = tokens(line.text), typed = tokens(answer)
  const describe = (s: string) => ({ lower: s.toLowerCase(), word: /[\p{L}\p{N}]/u.test(s) })
  const left = source.map(describe), right = typed.map(describe)
  const replace = (i: number, j: number) => left[i].lower === right[j].lower ? 1 : left[i].word === right[j].word ? 2 : 3
  const cost = Array.from({ length: source.length + 1 }, () => new Uint16Array(typed.length + 1))
  for (let i = 0; i <= source.length; i++) cost[i][0] = 2 * i
  for (let j = 0; j <= typed.length; j++) cost[0][j] = 2 * j
  for (let i = 1; i <= source.length; i++) {
    for (let j = 1; j <= typed.length; j++) {
      cost[i][j] = source[i - 1] === typed[j - 1] ? cost[i - 1][j - 1] :
        Math.min(cost[i - 1][j - 1] + replace(i - 1, j - 1), cost[i - 1][j] + 2, cost[i][j - 1] + 2)
    }
  }
  const edits: CopyEdit[] = []
  let i = source.length, j = typed.length
  while (i || j) {
    if (i && j && source[i - 1] === typed[j - 1]) { i--; j-- }
    else if (i && j && cost[i][j] === cost[i - 1][j - 1] + replace(i - 1, j - 1)) edits.push({ expected: source[--i], typed: typed[--j] })
    else if (i && cost[i][j] === cost[i - 1][j] + 2) edits.push({ expected: source[--i], typed: '' })
    else edits.push({ expected: '', typed: typed[--j] })
  }
  return { line, answer: answer.trim(), edits: edits.reverse() }
}
export function retryLines(results: CopyResult[]) {
  return results.filter(result => result.edits.length).map(result => result.line)
}
