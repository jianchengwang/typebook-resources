import type { StoryPage } from './storybook.ts'

/** Existing books stay readable. Only changes observed in this editor trigger review. */
export function editEnglish(page: StoryPage, next: string) {
  if (page.text.trim() !== next.trim() && page.translationZh?.trim()) page.translationNeedsReview = true
  page.text = next
}

export function editChinese(page: StoryPage, next: string) {
  page.translationZh = next
  if (!next.trim()) delete page.translationNeedsReview
}

export function acceptTranslation(page: StoryPage, translation = page.translationZh) {
  if (!translation?.trim() || !page.text.trim()) return
  page.translationZh = translation
  delete page.translationNeedsReview
}

/** One policy for the reader, subtitle preview and exported video. Never discard the draft. */
export function publishedTranslation(page: StoryPage) {
  return page.translationNeedsReview || !page.text.trim() ? '' : page.translationZh?.trim() ?? ''
}

export function needsChinese(page: StoryPage) {
  return !!page.text.trim() && !page.translationZh?.trim()
}

/** The preview reports the whole export, not only the currently visible page.
 * Illustration-only pages have no subtitles and do not need a translation. */
export function subtitleCoverage(pages: StoryPage[]) {
  const missing = pages.flatMap((page, i) => needsChinese(page) ? [i + 1] : [])
  const review = reviewPageNumbers(pages)
  const bilingual = pages.filter(page => publishedTranslation(page)).length
  return { bilingual, total: bilingual + missing.length + review.length, missing, review }
}

export function reviewPageNumbers(pages: StoryPage[]) {
  return pages.flatMap((page, index) => page.translationNeedsReview && page.translationZh?.trim() && page.text.trim() ? [index + 1] : [])
}

/** A soft line wrap is not a paragraph boundary. Preserve ambiguous translations as one block. */
export function translationParagraphs(text: string) {
  if (!text.trim()) return []
  const blocks = text.trim().split(/\r?\n[ \t]*\r?\n+/).map(block => block.trim()).filter(Boolean)
  if (blocks.length > 1) return blocks
  const lines = text.trim().split(/\r?\n/).map(line => line.trim()).filter(Boolean)
  return lines.every(line => /[。！？!?…][”’」』）]*$/u.test(line)) ? lines : blocks
}
