import test from 'node:test'
import assert from 'node:assert/strict'
import { drawSceneCaption, sceneCaptionCues, sceneCaptions, sceneLayout } from '../utils/storybookCaptions.ts'

function canvasContext() {
  return {
    boxes: [],
    rects: [],
    text: [],
    measureText: text => ({ width: text.length * 18 }),
    beginPath() {},
    roundRect(...box) { this.boxes.push(box) },
    fillRect(...rect) { this.rects.push(rect) },
    fill() {},
    fillText(...line) { this.text.push(line) }
  }
}

test('portrait and landscape captions fit the selected frame and retain all spoken words', () => {
  globalThis.document = { createElement: () => ({ getContext: () => canvasContext() }) }
  const text = 'The little fox walked carefully across the windy hillside. Then she found a warm and wonderful lantern.'
  assert.deepEqual(sceneLayout('landscape').width, 1280)
  assert.deepEqual(sceneLayout('landscape').height, 720)
  assert.deepEqual(sceneLayout('portrait').width, 720)
  assert.deepEqual(sceneLayout('portrait').height, 1280)
  for (const orientation of ['landscape', 'portrait']) {
    const captions = sceneCaptions(text, orientation)
    assert.equal(captions.flat().join(' '), text)
    assert.equal(captions.length, 2)
    assert.ok(captions.flat().every(line => line.length * 18 <= sceneLayout(orientation).captionWidth))
  }
})

test('long bilingual sentences and pasted soft wraps stay in one cue per paragraph', () => {
  globalThis.document = { createElement: () => ({ getContext: () => canvasContext() }) }
  const long = 'Dr. Fox walked ' + 'very slowly '.repeat(20) + 'home.'
  const text = long.replace('walked ', 'walked\r\n') + '\n\nnext morning'
  for (const orientation of ['portrait', 'landscape']) {
    const cues = sceneCaptionCues(text, orientation, '狐狸终于回到家了。第二天早上。')
    assert.deepEqual(cues.map(cue => cue.lines.join(' ')), [long, 'next morning'])
    assert.deepEqual(cues[0].chinese, [['狐狸终于回到家了。']])
  }
})

test('portrait video copy sits in a separate panel below the 4:5 artwork', () => {
  const context = canvasContext(), layout = sceneLayout('portrait')
  assert.equal(layout.artHeight, 900)
  drawSceneCaption(context, ['A quiet evening.'], 'portrait', true)
  assert.deepEqual(context.rects[0], [0, layout.artHeight, layout.width, layout.height - layout.artHeight])
  assert.equal(context.boxes.length, 0)
  assert.equal(context.text[0][1], layout.width / 2)
  assert.equal(context.text[0][2], layout.artHeight + (layout.height - layout.artHeight) / 2)
})

test('translated captions use the original English cues and stay inside each frame', () => {
  globalThis.document = { createElement: () => ({ getContext: () => canvasContext() }) }
  const english = 'A kite floats. The little bird sings.'
  const first = '纸风筝轻轻飘过安静的小河'.repeat(20) + '。'
  for (const orientation of ['portrait', 'landscape']) {
    const layout = sceneLayout(orientation)
    const cues = sceneCaptionCues(english, orientation, first + '小鸟唱歌。')
    assert.deepEqual(cues.map(cue => cue.lines), sceneCaptions(english, orientation))
    assert.equal(cues[0].chinese.flat().join(''), first)
    assert.deepEqual(cues[1].chinese, [['小鸟唱歌。']])
    for (const cue of cues) for (const screen of cue.chinese) {
      assert.equal(cue.chinese.length, 1)
      const context = canvasContext()
      drawSceneCaption(context, cue.lines, orientation, true, screen)
      for (const [line, , height] of context.text) {
        assert.ok(context.measureText(line).width <= layout.captionWidth)
        assert.ok(height > (orientation === 'portrait' ? layout.artHeight : layout.height * .64) && height < layout.height)
      }
    }
    assert.ok(sceneCaptionCues(english, orientation, '  ').every(cue => !cue.chinese.length))
    assert.deepEqual(sceneCaptionCues('', orientation, first), [])
    const unmatched = sceneCaptionCues(english, orientation, '整页译文')
    assert.ok(unmatched.every(cue => cue.chinese.flat().join('') === '整页译文'))
  }
})

test('landscape video captions stay in a restrained overlay near the bottom', () => {
  const context = canvasContext(), layout = sceneLayout('landscape')
  drawSceneCaption(context, ['A quiet evening.'], 'landscape', true)
  const [left, top, width, height] = context.boxes[0]
  assert.equal(left + width / 2, layout.width / 2)
  assert.ok(top > layout.height * .7 && top + height < layout.height)
  assert.equal(context.text[0][1], layout.width / 2)
})

test('both MP4 layouts separate an unpunctuated heading and align Chinese clauses', () => {
  globalThis.document = { createElement: () => ({ getContext: () => canvasContext() }) }
  const source = 'Dawn\r\n\r\nA fox woke.\n\nIt ran.'
  const translation = '小狐狸醒了，跑了起来。'
  for (const orientation of ['portrait', 'landscape']) {
    const cues = sceneCaptionCues(source, orientation, translation)
    assert.deepEqual(cues.map(c => c.lines), [['Dawn'], ['A fox woke.'], ['It ran.']])
    assert.deepEqual(cues.map(c => c.chinese.flat().join('')), ['', '小狐狸醒了，', '跑了起来。'])
    assert.ok(cues.every(c => c.review))
    const manual = sceneCaptionCues('Hello! Good night.', orientation, '你好！朋友。\n晚安。')
    assert.deepEqual(manual.map(c => c.chinese.flat().join('')), ['你好！朋友。', '晚安。'])
  }
})
