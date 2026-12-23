import test from 'node:test'
import assert from 'node:assert/strict'
import { newStorybook, validateStorybook } from '../utils/storybook.ts'
import { acceptTranslation, editChinese, editEnglish, publishedTranslation, reviewPageNumbers, subtitleCoverage, translationParagraphs } from '../utils/storyTranslation.ts'

test('a saved translation cannot be silently reused after English edits, including across save and restore', () => {
  const book = newStorybook()
  const [page] = book.pages
  editEnglish(page, 'We rode the bus.')
  editChinese(page, '我们坐了公交车。')
  assert.equal(publishedTranslation(page), '我们坐了公交车。')
  editEnglish(page, ' We rode the bus. ')
  assert.deepEqual(reviewPageNumbers(book.pages), [])
  editEnglish(page, 'We walked home.')
  const saved = JSON.parse(JSON.stringify(book))
  assert.equal(validateStorybook(saved), true)
  const loaded = saved.pages[0]
  assert.equal(loaded.translationZh, '我们坐了公交车。')
  assert.equal(publishedTranslation(loaded), '')
  assert.deepEqual(reviewPageNumbers(saved.pages), [1])
  editChinese(loaded, '我们走回家了。')
  assert.equal(publishedTranslation(loaded), '')
  acceptTranslation(loaded)
  assert.equal(publishedTranslation(loaded), '我们走回家了。')
  assert.deepEqual(reviewPageNumbers(saved.pages), [])
  editEnglish(loaded, 'We ran home.')
  acceptTranslation(loaded, '我们跑回家了。')
  assert.equal(publishedTranslation(loaded), '我们跑回家了。')
  editEnglish(loaded, '')
  acceptTranslation(loaded)
  assert.equal(publishedTranslation(loaded), '')
  editChinese(loaded, '')
  assert.equal(loaded.translationNeedsReview, undefined)
  loaded.translationNeedsReview = 'yes'
  assert.equal(validateStorybook(saved), false)
})

test('soft Chinese wraps stay together; explicit paragraphs and complete sentences can be paired', () => {
  assert.deepEqual(translationParagraphs(' 小猫在花园里\n看见一只蝴蝶。 '), ['小猫在花园里\n看见一只蝴蝶。'])
  assert.deepEqual(translationParagraphs('第一段\r\n\r\n第二段'), ['第一段', '第二段'])
  assert.deepEqual(translationParagraphs('“走吧！”\n小猫跟上了。'), ['“走吧！”', '小猫跟上了。'])
  assert.deepEqual(translationParagraphs(' '), [])
})

test('export coverage distinguishes untranslated pages from pending edits and ignores picture-only pages', () => {
  const ready = { text: 'Today.', translationZh: '今天。' }
  const pending = { text: 'Tonight.', translationZh: '昨晚。', translationNeedsReview: true }
  const blank = { text: 'Tomorrow.', translationZh: '  ' }
  const pages = [ready, { text: ' ' }, blank, pending, { text: 'Later.' }]
  assert.deepEqual(subtitleCoverage(pages), { bilingual: 1, total: 4, missing: [3, 5], review: [4] })
  editChinese(blank, '明天。')
  editChinese(pending, '今晚。')
  assert.deepEqual(subtitleCoverage(pages), { bilingual: 2, total: 4, missing: [5], review: [4] })
  acceptTranslation(pending)
  assert.deepEqual(subtitleCoverage(pages.toReversed()), { bilingual: 3, total: 4, missing: [1], review: [] })
  assert.equal(ready.translationZh, '今天。')
})
