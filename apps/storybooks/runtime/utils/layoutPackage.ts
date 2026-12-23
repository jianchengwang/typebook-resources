import type {LocalEntry} from '../../../utils/localDatabase.ts'
import {validCharacter,validStyle,validateStorybook,type Storybook,type StoryCharacter,type SavedArtStyle} from './storybook.ts'

// Only typed book records are portable. App ids, settings keys and arbitrary
// records never come from an archive. Book links are local to a single app.
export type LayoutPackage={
  books:{id:string;book:Storybook;page?:string}[]
  characters:StoryCharacter[]
  styles:SavedArtStyle[]
  active?:string
}
function ensure(value:unknown):asserts value{
  if(!value)throw Error('Invalid storybook data.')
}
function character(person:StoryCharacter){
  ensure(validCharacter(person))
  const {id,name,description,photo}=person
  return {id,name,description,photo}
}
function defined<T extends object>(record:T):T{
  for(const key of Object.keys(record) as (keyof T)[])if(record[key]===undefined)delete record[key]
  return record
}
function layout(value:Storybook):Storybook{
  ensure(validateStorybook(value))
  const {version,title,artPreset,visualStyle,orientation,readingMode,subtitleMode,idea}=value
  const pages=value.pages.map(page=>{
    const {id,text,translationZh,translationNeedsReview,illustrationPrompt,image,characterIds,illustrationOrigin}=page
    let origin
    if(illustrationOrigin){
      const {bookId,pageId,title,number}=illustrationOrigin
      origin={bookId,pageId,title,number}
    }
    return defined({id,text,translationZh,translationNeedsReview,illustrationPrompt,image,characterIds,illustrationOrigin:origin})
  })
  return defined({version,title,artPreset,visualStyle,orientation,readingMode,subtitleMode,idea,pages,characters:value.characters?.map(character)})
}
export function cleanLayouts(input:LayoutPackage):LayoutPackage{
  ensure(input && Array.isArray(input.books) && Array.isArray(input.characters) && Array.isArray(input.styles))
  ensure(input.books.length+input.characters.length+input.styles.length<=10000)
  const ids=new Set<string>()
  const books=input.books.map(row=>{
    ensure(typeof row?.id==='string' && /^[a-zA-Z0-9_-]{1,100}$/.test(row.id) && !ids.has(row.id))
    ids.add(row.id)
    const book=layout(row.book)
    ensure(row.page===undefined || book.pages.some(p=>p.id===row.page))
    return {id:row.id,book,page:row.page}
  })
  ensure(input.active===undefined || ids.has(input.active))
  const characters=input.characters.map(character)
  const styles=input.styles.map(s=>{
    ensure(validStyle(s) && s.name===s.name.trim())
    return defined({name:s.name,artPreset:s.artPreset,visualStyle:s.visualStyle})
  })
  ensure(new Set(characters.map(c=>c.id)).size===characters.length && new Set(styles.map(s=>s.name)).size===styles.length)
  return {books,characters,styles,active:input.active}
}

export function packLayouts(app:string,entries:LocalEntry[],settings:Map<string,unknown>):LayoutPackage{
  const result:LayoutPackage={books:[],characters:[],styles:[]}
  const prefix='entity:app-data:'+app+':',setting='settings:typebookApp:'+app+':'
  for(const {key,value} of entries){
    ensure(key.startsWith(prefix))
    const sub=key.slice(prefix.length)
    if(sub.startsWith('book:')){
      const id=sub.slice(5),page=settings.get(setting+'page:'+id)
      ensure(validateStorybook(value))
      result.books.push({id,book:value,page:typeof page==='string' && value.pages.some(p=>p.id===page)?page:undefined})
      if(settings.get(setting+'active')===id)result.active=id
    }else if(sub==='character:'+value?.id)result.characters.push(value)
    else if(sub==='style:'+value?.name)result.styles.push(value)
    else throw Error('Unknown app record.')
  }
  const clean=cleanLayouts(result)
  const handles=new Map(clean.books.map(({id},i)=>[id,'book-'+(i+1)]))
  for(const entry of clean.books){
    entry.id=handles.get(entry.id)!
    for(const page of entry.book.pages){
      const origin=page.illustrationOrigin
      if(!origin)continue
      const source=handles.get(origin.bookId)
      if(source)origin.bookId=source
      else delete page.illustrationOrigin
    }
  }
  if(clean.active)clean.active=handles.get(clean.active)
  return clean
}

export function stageLayouts(app:string,layouts:LayoutPackage,rows:LocalEntry[]){
  const prefix='entity:app-data:'+app+':',setting='settings:typebookApp:'+app+':'
  const ids=new Map(layouts.books.map(item=>[item.id,crypto.randomUUID()]))
  for(const {id,book,page} of layouts.books){
    const key=ids.get(id)!
    const pages=book.pages.map(item=>{
      const copy={...item}
      const origin=item.illustrationOrigin
      // An illustration copied from a deleted book remains independent.
      if(origin){
        const bookId=ids.get(origin.bookId)
        if(bookId)copy.illustrationOrigin={...origin,bookId}
        else delete copy.illustrationOrigin
      }
      return copy
    })
    rows.push({key:prefix+'book:'+key,value:{...book,pages}})
    if(page)rows.push({key:setting+'page:'+key,value:page})
    if(id===layouts.active)rows.push({key:setting+'active',value:key})
  }
  for(const value of layouts.characters)rows.push({key:prefix+'character:'+value.id,value})
  for(const value of layouts.styles)rows.push({key:prefix+'style:'+value.name,value})
}
