export {format,labels,shapes,plain,parse,type ChatStory as AppArtifact} from './storybooks/artifact.ts'
export const matchesRequest=(q:string)=>/绘本|絵本|\b(?:storybook|picture book)\b/i.test(q)
export const quantities={storybook:'pages'} as const
export const maximum={storybook:12} as const
export const matchesFence=(source:string)=>/(^|\n) {0,3}(`{3,}|~{3,})\s*storybook\s*(\n|$)/i.test(source)
