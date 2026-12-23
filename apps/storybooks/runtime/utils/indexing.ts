export type LayoutLabel={app:string;id:string;title:string;pages:string[];pictures:number;excerpt:string}
export function layoutLabel(key:string,value:any):LayoutLabel|undefined{
  const match=/^entity:app-data:(companion|[a-f0-9-]{36}):book:([a-zA-Z0-9_-]{1,100})$/.exec(key)
  if(!match)return
  const [,app,id]=match
  const title=typeof value?.title==='string'?value.title.slice(0,120):''
  const pages=Array.isArray(value?.pages)&&value.pages.length<=20?value.pages:[]
  let excerpt='',pictures=0
  const ids:string[]=[]
  for(const page of pages){
    if(typeof page?.id!=='string'||page.id.length>100)continue
    ids.push(page.id)
    if(page.image)pictures++
    if(!excerpt && typeof page.text==='string')excerpt=page.text.trim().slice(0,180)
  }
  if(!excerpt && typeof value?.idea==='string')excerpt=value.idea.trim().slice(0,180)
  return {app,id,title,pages:ids,pictures,excerpt}
}
export function appMedia(key:string,value:any,add:(object:Record<string,any>,field:string,encoding:'url')=>void){
    if(/^entity:app-data:[^:]+:book:/.test(key)){
      if(Array.isArray(value?.pages))for(const page of value.pages)if(page?.image)add(page,'image','url')
      if(Array.isArray(value?.characters))for(const person of value.characters)if(person?.photo)add(person,'photo','url')
    }else if(/^entity:app-data:[^:]+:character:/.test(key))add(value,'photo','url')
}
