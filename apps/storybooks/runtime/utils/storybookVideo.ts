import { AudioBufferSource, BufferTarget, CanvasSource, Mp4OutputFormat, Output, canEncodeAudio, canEncodeVideo } from 'mediabunny'
import { drawSceneArt, drawSceneCaption, sceneCaptionCues, sceneLayout, type SceneLayout } from './storybookCaptions'
import { publishedTranslation } from './storyTranslation'
import type { Storybook } from './storybook'
import { ttsService } from '../../../utils/tts'
import { narrationSynthesizer } from '@/platform/appModels'
import { changeReadingEngine, readReadingSettings } from '../../../utils/ttsSettings'

const fps = 24, sampleRate = 24000
const unsupported = 'This browser cannot encode an MP4 video. Try another browser or device.'

function makeCanvas(layout: SceneLayout) {
  const canvas = document.createElement('canvas')
  canvas.width = layout.width
  canvas.height = layout.height
  const context = canvas.getContext('2d', { alpha: false })
  if (!context) throw new Error(unsupported)
  return context
}

export async function exportStorybookVideo(book: Storybook, signal: AbortSignal, onPage: (number: number) => void, onVoice?: (name: string) => void) {
  const orientation = book.orientation ?? 'landscape'
  const layout = sceneLayout(orientation)
  const { width, height } = layout
  const videoConfig = { codec: 'avc' as const, bitrate: 3_000_000 }
  if (!await canEncodeVideo('avc', { width, height, bitrate: videoConfig.bitrate })) throw new Error(unsupported)
  if (!await canEncodeAudio('aac', { numberOfChannels: 1, sampleRate, bitrate: 96000 })) {
    const { registerAacEncoder } = await import('@mediabunny/aac-encoder').catch(() => { throw new Error('Video encoder unavailable. Save your work and refresh the page.') })
    registerAacEncoder()
  }
  signal.throwIfAborted()
  const frame = makeCanvas(layout), art = makeCanvas(layout), previous = makeCanvas(layout)
  const pages = book.pages.map(page => ({
    image: page.image,
    captions: sceneCaptionCues(page.text, orientation, book.subtitleMode === 'bilingual' ? publishedTranslation(page) : undefined)
  }))
  if (!pages.some(page => page.captions.length)) throw new Error('Add English narration to at least one page before exporting.')

  const output = new Output({ format: new Mp4OutputFormat({ fastStart: 'in-memory' }), target: new BufferTarget() })
  const video = new CanvasSource(frame.canvas, videoConfig)
  const audio = new AudioBufferSource({ codec: 'aac', bitrate: 96000 })
  output.addVideoTrack(video, { frameRate: fps })
  output.addAudioTrack(audio)
  const settings = readReadingSettings()
  const cloud = narrationSynthesizer(settings.speed, 'video')
  const engines: Array<'tiny-voca' | 'paradee'> = settings.engine === 'paradee' ? ['paradee', 'tiny-voca'] : ['tiny-voca', 'paradee']
  const voices = engines.map(engine => {
    const { voiceId, speed, enableCache } = changeReadingEngine(settings, engine)
    return {
      name: engine === 'paradee' ? 'Paradee' : 'Tiny Voca',
      speak: (text: string) => ttsService.synthesize(text, { engine, voiceId, speed, enableCache, signal })
    }
  })
  if (cloud) voices.unshift({ name: '', speak: text => cloud(text, AbortSignal.any([signal, AbortSignal.timeout(60000)])) })
  // Once a provider fails, keep the replacement for the rest of this export.
  async function narrate(text: string) {
    for (const voice of voices.slice()) {
      signal.throwIfAborted()
      try {
        const buffer = await voice.speak(text)
        signal.throwIfAborted()
        if (!buffer.length || buffer.sampleRate !== sampleRate) throw new Error('Invalid narration audio')
        onVoice?.(voice.name)
        return buffer
      } catch {
        signal.throwIfAborted()
        voices.shift()
      }
    }
    throw new Error('No narration available on page {page}. Check the English text and local reading engines.')
  }
  let frameNumber = 0
  async function writeSegment(frameCount: number, narration?: AudioBuffer, draw?: (index: number) => void) {
    const samples = new AudioBuffer({ numberOfChannels: 1, length: frameCount * sampleRate / fps, sampleRate })
    if (narration) samples.getChannelData(0).set(narration.getChannelData(0))
    await audio.add(samples)
    for (let index = 0; index < frameCount; index++) {
      signal.throwIfAborted()
      draw?.(index)
      await video.add(frameNumber++ / fps, 1 / fps)
    }
  }
  try {
    await output.start()
    for (const [index, page] of pages.entries()) {
      signal.throwIfAborted()
      onPage(index + 1)
      const illustration = page.image ? new Image() : null
      if (illustration) {
        illustration.src = page.image
        await illustration.decode().catch(() => { throw new Error('Cannot read the illustration on page {page}. Replace it and retry.') })
      }
      drawSceneArt(art, illustration, layout)
      frame.drawImage(art.canvas, 0, 0)
      if (index > 0) {
        const steps = 12
        await writeSegment(steps, undefined, step => {
          const edge = width * Math.cos((step + 1) / steps * Math.PI / 2)
          frame.drawImage(art.canvas, 0, 0)
          if (edge < 1) return
          frame.drawImage(previous.canvas, 0, 0, edge, height)
          const shade = frame.createLinearGradient(0, 0, edge, 0)
          shade.addColorStop(0, 'transparent')
          shade.addColorStop(1, 'rgba(52, 40, 30, .32)')
          frame.fillStyle = shade
          frame.fillRect(0, 0, edge, height)
        })
      }
      if (!page.captions.length) await writeSegment(2 * fps)
      for (const { lines, chinese } of page.captions) {
        signal.throwIfAborted()
        const narration = await narrate(lines.join(' '))
        signal.throwIfAborted()
        const frames = Math.ceil(narration.duration * fps) + 3
        if (chinese.length > frames) throw new Error('Shorten the Chinese translation on page {page} to fit the English narration.')
        let displayed = -1
        await writeSegment(frames, narration, index => {
          const screen = Math.floor(index * chinese.length / frames)
          if (screen === displayed) return
          displayed = screen
          frame.drawImage(art.canvas, 0, 0)
          drawSceneCaption(frame, lines, orientation, !!page.image, chinese[screen])
        })
      }
      // Only the artwork turns. Never compress the outgoing subtitle into the next scene.
      previous.drawImage(art.canvas, 0, 0)
    }
    signal.throwIfAborted()
    await output.finalize()
    return new Blob([output.target.buffer!], { type: 'video/mp4' })
  } catch (error) {
    if (output.state !== 'finalized' && output.state !== 'canceled') await output.cancel().catch(() => {})
    throw error
  }
}
