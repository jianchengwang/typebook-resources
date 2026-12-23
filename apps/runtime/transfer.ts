export {packLayouts,cleanLayouts,stageLayouts,type LayoutPackage} from './storybooks/utils/layoutPackage.ts'
export function appPreferences(data:string,key:string){
  return key.startsWith(data+'book:')?['page:'+key.slice(data.length+5)]:[]
}
export const sharedPreferences=['active']
