import { prepareSpokenText } from '../../../utils/spokenText.ts'
import { speechSentences } from '../../../utils/speechText.ts'

/** Preserve the page verbatim and map the TTS chunk index to its complete sentence. */
export function storyNarrationParts(source: string) {
  const spoken = prepareSpokenText(source, { preserveLineBreaks: true })
  const parts: { text: string; firstChunk: number; lastChunk: number }[] = []
  let sourceCursor = 0, spokenCursor = 0, nextChunk = 0
  for (const sentence of speechSentences(spoken.text, true)) {
    const start = spoken.text.indexOf(sentence, spokenCursor)
    spokenCursor = start + sentence.length
    const first = spoken.sourceOffsets[start], end = spoken.sourceOffsets[spokenCursor - 1] + 1
    if (first > sourceCursor) parts.push({ text: source.slice(sourceCursor, first), firstChunk: -1, lastChunk: -1 })
    const firstChunk = nextChunk
    nextChunk++
    parts.push({ text: source.slice(first, end), firstChunk, lastChunk: nextChunk - 1 })
    sourceCursor = end
  }
  if (sourceCursor < source.length) parts.push({ text: source.slice(sourceCursor), firstChunk: -1, lastChunk: -1 })
  return parts
}

/** Small, local-only exercises based on the text already in a storybook. */
export function storySentences(text: string): string[] {
  const content = text.trim()
  if (!content) return []
  const Segmenter = (Intl as typeof Intl & { Segmenter?: new (locale: string, options: { granularity: 'sentence' }) => { segment(input: string): Iterable<{ segment: string }> } }).Segmenter
  const parts = Segmenter
    ? Array.from(new Segmenter('en', { granularity: 'sentence' }).segment(content), part => part.segment)
    : content.split(/(?<=[.!?])\s+|\n+/)
  return parts.map(part => part.trim()).filter(part => /[a-z]/i.test(part))
}

/** Keep the spelling from the page but present each English word only once. */
export function storyWords(text: string): string[] {
  const seen = new Set<string>()
  return (text.match(/[a-z]+(?:['’][a-z]+)*/gi) || []).filter(word => {
    const key = word.toLowerCase().replace(/’/g, "'")
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
}

/** Dictation checks words, not capitalization, punctuation, or extra spaces. */
export function normalizeStudyAnswer(value: string): string {
  return value.normalize('NFKC').toLowerCase().replace(/['’]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim().replace(/\s+/g, ' ')
}

export function studyAnswerMatches(answer: string, expected: string): boolean {
  const normalized = normalizeStudyAnswer(answer)
  return !!normalized && normalized === normalizeStudyAnswer(expected)
}
