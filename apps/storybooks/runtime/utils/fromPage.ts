import { newStoryPage, validateStorybook, type Storybook, STORYBOOK_MAX_PAGES } from './storybook.ts'
import type { PageState } from '../../../utils/pageProgress.ts'

// Render only text and media owned by this session. Never accept a stored book id.
export function bookFromPage(state:PageState, key:string, media:ReadonlyMap<string,string>):Storybook {
  function row(v:unknown) {
    if (!v || typeof v!=='object' || Array.isArray(v)) throw new Error('Invalid page.')
    return v as PageState
  }
  function text(v:unknown) {
    if (v===undefined) return ''
    if (typeof v!=='string') throw new Error('Invalid text.')
    return v.trim()
  }
  const draft=row(state[key])
  if (!Array.isArray(draft.pages) || !draft.pages.length || draft.pages.length>STORYBOOK_MAX_PAGES) throw new Error('Invalid pages.')
  const book:Storybook={
    version:1, title:text(draft.title), visualStyle:text(draft.visualStyle),
    pages:draft.pages.map(value=>{
      const page=row(value)
      const field=text(page.imageKey)
      const token=field && Object.hasOwn(state,field) ? text(state[field]) : ''
      const image=token ? media.get(token) : ''
      if (image===undefined) throw new Error('Missing image.')
      return {...newStoryPage(),text:text(page.text),illustrationPrompt:text(page.illustrationPrompt),
        translationZh:text(page.translationZh),image}
    })
  }
  if (book.pages.some(page=>!page.text) || !validateStorybook(book)) throw new Error('Invalid book.')
  return book
}
