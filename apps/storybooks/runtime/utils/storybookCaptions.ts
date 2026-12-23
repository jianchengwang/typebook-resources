import { prepareSpokenText } from '../../../utils/spokenText.ts'
import { speechSentences } from '../../../utils/speechText.ts'

export type SceneOrientation = 'landscape' | 'portrait'
export interface SceneLayout {
  width: number
  height: number
  artHeight: number
  captionWidth: number
  captionFont: string
  lineHeight: number
}

export function sceneLayout(orientation: SceneOrientation = 'landscape'): SceneLayout {
  return orientation === 'portrait'
    ? { width: 720, height: 1280, artHeight: 900, captionWidth: 600, captionFont: '500 42px Georgia, serif', lineHeight: 54 }
    : { width: 1280, height: 720, artHeight: 720, captionWidth: 1120, captionFont: '500 38px Georgia, serif', lineHeight: 48 }
}

const chineseFont = '500 30px "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif'
const chineseLineHeight = 38

function englishSentenceCues(text: string, orientation: SceneOrientation) {
  const layout = sceneLayout(orientation)
  const context = document.createElement('canvas').getContext('2d')
  if (!context) throw new Error('Canvas is unavailable.')
  context.font = layout.captionFont
  return speechSentences(prepareSpokenText(text, { preserveLineBreaks: true }).text, true).map(sentence => {
    const lines: string[] = []
    let line = ''
    for (const word of sentence.split(/\s+/)) {
      const candidate = line ? `${line} ${word}` : word
      if (line && context.measureText(candidate).width > layout.captionWidth) {
        lines.push(line)
        line = word
      } else line = candidate
    }
    if (line) lines.push(line)
    return lines
  }).filter(lines => /[a-z0-9]/i.test(lines.join(' ')))
}

export function sceneCaptions(text: string, orientation: SceneOrientation = 'landscape') {
  return englishSentenceCues(text, orientation)
}

function alignTranslation(text: string, sentences: string[][]) {
  const count = sentences.length
  const rows = text.trim().split(/\r?\n+/).map(line => line.trim()).filter(Boolean)
  if (rows.length === count) return { parts: rows, review: false }
  const units = rows.flatMap(row => row.split(/(?<=[。！？!?…][”’」』）]?)(?![。！？!?…”’」』）])|(?<=\.)(?=\s|[\u3400-\u9fff])/u)).map(part => part.trim()).filter(Boolean)
  if (units.length === count) return { parts: units, review: false }
  const clauses = units.flatMap(unit => unit.split(/(?<=[，；、,;：:])(?!\d)/u)).filter(Boolean)
  if (clauses.length === count) return { parts: clauses, review: true }
  // A short, unpunctuated heading often has no translated counterpart.
  if (clauses.length === count - 1 && !/[.!?]/.test(sentences[0].join(' '))) {
    return { parts: ['', ...clauses], review: true }
  }
  // Keep indivisible phrases intact, distributing only at punctuation boundaries.
  const chunks = units.length >= count ? units : clauses
  return { review: true, parts: sentences.map((_, i) => {
    const start = Math.floor(i * chunks.length / count)
    const end = Math.max(start + 1, Math.floor((i + 1) * chunks.length / count))
    return chunks.slice(start, end).join('')
  }) }
}

export function sceneCaptionCues(text: string, orientation: SceneOrientation, translation = '') {
  const sentences = englishSentenceCues(text, orientation)
  if (!translation.trim()) return sentences.map(lines => ({ lines, review: false, chinese: [] as string[][] }))
  const { parts, review } = alignTranslation(translation, sentences)
  const layout = sceneLayout(orientation)
  const context = document.createElement('canvas').getContext('2d')!
  context.font = chineseFont
  return sentences.map((english, index) => {
    const lines: string[] = []
    let current = ''
    for (const character of parts[index]) {
      if (character === '\n' || (current && context.measureText(current + character).width > layout.captionWidth)) {
        if (current.trim()) lines.push(current.trim())
        current = ''
      }
      if (character !== '\n') current += character
    }
    if (current.trim()) lines.push(current.trim())
    return { lines: english, review, chinese: lines.length ? [lines] : [] }
  })
}

export function drawSceneArt(context: CanvasRenderingContext2D, image: HTMLImageElement | null, layout: SceneLayout) {
  context.fillStyle = '#fbf4df'
  context.fillRect(0, 0, layout.width, layout.height)
  if (layout.artHeight < layout.height) {
    context.fillStyle = '#f2e8d2'
    context.fillRect(0, 0, layout.width, layout.artHeight)
  }
  if (!image) return
  const scale = Math.max(layout.width / image.naturalWidth, layout.artHeight / image.naturalHeight)
  const width = image.naturalWidth * scale, height = image.naturalHeight * scale
  context.save()
  context.beginPath()
  context.rect(0, 0, layout.width, layout.artHeight)
  context.clip()
  context.drawImage(image, (layout.width - width) / 2, (layout.artHeight - height) / 2, width, height)
  context.restore()
}

export function drawSceneCaption(context: CanvasRenderingContext2D, lines: string[], orientation: SceneOrientation, illustrated: boolean, chinese: string[] = []) {
  const layout = sceneLayout(orientation)
  const naturalHeight = lines.length * layout.lineHeight + chinese.length * chineseLineHeight
  const available = orientation === 'portrait' ? layout.height - layout.artHeight - 40 : layout.height * .32
  const scale = Math.min(1, available / Math.max(1, naturalHeight))
  const lineHeight = layout.lineHeight * scale, zhHeight = chineseLineHeight * scale
  const textHeight = naturalHeight * scale
  let center = illustrated ? layout.height * .82 : layout.height / 2
  if (orientation === 'portrait') {
    const panelHeight = layout.height - layout.artHeight
    context.fillStyle = '#fbf4df'
    context.fillRect(0, layout.artHeight, layout.width, panelHeight)
    context.fillStyle = 'rgba(66, 51, 36, .16)'
    context.fillRect(0, layout.artHeight, layout.width, 2)
    context.fillStyle = '#352b22'
    center = layout.artHeight + panelHeight / 2
  } else {
    context.font = chineseFont
    const chineseWidth = Math.max(0, ...chinese.map(line => context.measureText(line).width))
    context.font = layout.captionFont
    const boxWidth = Math.min(layout.captionWidth, Math.max(chineseWidth, ...lines.map(line => context.measureText(line).width))) + 40
    const boxHeight = 20 + textHeight
    context.fillStyle = 'rgba(24, 26, 23, .72)'
    context.beginPath()
    context.roundRect((layout.width - boxWidth) / 2, center - boxHeight / 2, boxWidth, boxHeight, 16)
    context.fill()
    context.fillStyle = '#fffaf0'
  }
  context.textAlign = 'center'
  context.textBaseline = 'middle'
  const top = center - textHeight / 2
  const scaled = (font: string) => font.replace(/\d+px/, size => parseInt(size) * scale + 'px')
  context.font = scaled(layout.captionFont)
  lines.forEach((line, index) => context.fillText(line, layout.width / 2, top + (index + .5) * lineHeight, layout.captionWidth))
  context.font = scaled(chineseFont)
  chinese.forEach((line, index) => context.fillText(line, layout.width / 2, top + lines.length * lineHeight + (index + .5) * zhHeight, layout.captionWidth))
}
