import type {StorybookAlbum} from './storybooks/utils/storybookStorage'
import {bookStore} from './storybooks/utils/storybookStorage'
export {bookLabels as listAlbums} from './storybooks/utils/storybookStorage'
export {default as AlbumCover} from './storybooks/components/AlbumCover.vue'
export type SelectedAlbum=StorybookAlbum & {slug?:string;app:string}
export function albumRoute(album:SelectedAlbum,pageId:string){
  const params={bookId:album.id,pageId}
  return album.slug?{name:'storybook-page',params:{...params,slug:album.slug}}:{name:'companion-page',params}
}
export function readAlbum(owner:string,label:{app:string;slug?:string;id:string}){
  return bookStore(label.slug?label.app:undefined).readIllustrationAlbum(owner,label.id)
}
export const albumLabels={'error': 'Could not load storybooks. Check browser storage and try again.', 'open': 'Open story page', 'empty': 'Untitled story', 'search': 'Search storybooks', 'title': 'Storybook albums'} as const
