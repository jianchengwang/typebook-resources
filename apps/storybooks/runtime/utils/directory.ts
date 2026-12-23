import {STORAGE_DIRECTORY,type Usage} from '../../../utils/storageDirectory.ts'
// Story titles and reading positions can be listed without opening any book
// or loading the photos on its pages. Resolve installed app names in the same snapshot.
export type AlbumLabel=LayoutLabel & {slug?:string;source?:string}
export function layoutDirectory(db:IDBDatabase,owner:string,appId?:string){
  const prefix='entity:app-data:'+(appId?appId+':book:':'')
  const range=(p:string)=>IDBKeyRange.bound(p,p+'\uffff')
  return new Promise<AlbumLabel[]>((resolve,reject)=>{
    const tx=db.transaction(['entries',STORAGE_DIRECTORY])
    const profile=tx.objectStore('entries').get('profile')
    const labels=tx.objectStore(STORAGE_DIRECTORY)
    const books=labels.getAll(range(prefix))
    const apps=labels.getAll(range('entity:apps:'))
    tx.onabort=()=>reject(tx.error)
    tx.oncomplete=()=>{
      if(!owner || profile.result?.value?.id!==owner)return reject(Error('Local data changed.'))
      const names=new Map((apps.result as Usage[]).flatMap(({app})=>app?[[app.id,app] as const]:[]))
      const result:AlbumLabel[]=[]
      for(const {layout} of books.result as Usage[]){
        if(!layout)continue
        const app=names.get(layout.app)
        if(app)result.push({...layout,slug:app.slug,source:app.name})
        else if(layout.app==='companion')result.push(layout)
      }
      resolve(result)
    }
  })
}

import type {LayoutLabel} from './indexing.ts'
