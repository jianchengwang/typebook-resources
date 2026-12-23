import type {StorybookAlbum} from './storybooks/utils/storybookStorage'
import {bookLabels,companionBooks} from './storybooks/utils/storybookStorage'
export const listAlbums=(owner:string)=>bookLabels(owner,'companion')
export {default as AlbumCover} from './storybooks/components/AlbumCover.vue'
export type SelectedAlbum=StorybookAlbum & {app:string}
export function albumRoute(album:SelectedAlbum,pageId:string){
  return {name:'companion-page',params:{bookId:album.id,pageId}}
}
export function readAlbum(owner:string,label:{id:string}){
  return companionBooks.readIllustrationAlbum(owner,label.id)
}
export const albumLabels={'error': 'Could not load storybooks. Check browser storage and try again.', 'open': 'Open story page', 'empty': 'Untitled story', 'search': 'Search storybooks', 'title': 'Storybook albums'} as const
