import type {Storybook} from './utils/storybook.ts'
import type {InjectionKey} from 'vue'
export const openCompanionStory:InjectionKey<(id:string)=>void>=Symbol('openCompanionStory')
export type ChatStory = {
  type: 'storybook'; title: string; visualStyle: string
  pages: { text: string; translationZh?: string; illustrationPrompt: string }[]
}
export function toStorybook(artifact: ChatStory): Storybook {
  return {
    version: 1, title: artifact.title, visualStyle: artifact.visualStyle,
    readingMode: artifact.pages.some(page => page.translationZh) ? 'bilingual' : 'english',
    pages: artifact.pages.map(page => ({ ...page, id: crypto.randomUUID(), image: '' }))
  }
}

export const labels={storybook:'Storybook'} as const
export const shapes={
  storybook: `Storybook: {"type":"storybook","title":"…","visualStyle":"…","pages":[{"text":"English story text","translation":"optional translation in the requested language or the learner’s first language","illustrationPrompt":"…"}]} (1–20 pages, omit translation unless asked).`,
}
export const format='storybook'
export function plain(artifact:ChatStory){return artifact.pages.map(page=>page.text).join('\n')}
export function parse(type:unknown,title:string,value:Record<string,unknown>,{list,text,record}:{
list:(v:unknown,n:number)=>unknown[];text:(v:unknown,n:number)=>string;record:(v:unknown)=>Record<string,unknown>
}):ChatStory|undefined{
    if (type === 'storybook') {
      const pages = list(value.pages, 20).map(raw => {
        const page = record(raw)
        const story = text(page.text, 1200)
        const translation = page.translationZh ?? page.translation
        return {
          text: story, illustrationPrompt: page.illustrationPrompt ? text(page.illustrationPrompt, 2000) : story,
          ...(translation ? { translationZh: text(translation, 1200) } : {})
        }
      })
      return { type, title, pages, visualStyle: value.visualStyle ? text(value.visualStyle, 2000) : '' }
    }
}
