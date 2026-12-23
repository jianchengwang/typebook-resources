import {ref,computed} from 'vue'
import {ElMessage} from 'element-plus'
import {useI18n} from '@/i18n'
import type {usePageStorage} from '@/composables/usePageStorage'
export function useOutput(storage:ReturnType<typeof usePageStorage>){
const {state,photos,edit,accepts,applyResult,failure:storageFailure}=storage
const {t}=useI18n()
const output=ref<{draft:import('./utils/storybook').Storybook;fields:string[];save:(i:number,image:string,signal:AbortSignal)=>Promise<boolean>}>()
const openingOutput=ref(false)
const publishing=computed(()=>openingOutput.value || !!output.value)
async function publish(key:string,signal:AbortSignal) {
  if (!state.value || publishing.value) return
  openingOutput.value=true
  try {
    const {bookFromPage}=await import('./utils/fromPage')
    if (signal.aborted) return
    let expected=state.value
    const draft=bookFromPage(expected,key,photos())
    const pages=(expected[key] as {pages:{imageKey?:string}[]}).pages
    const keys=pages.map(p=>p.imageKey?.trim() || '')
    const fields=keys.map(k=>k && accepts(k,'image') && keys.indexOf(k)===keys.lastIndexOf(k) ? k : '')
    output.value={draft,fields,async save(i,image,request){
      const field=fields[i]
      if(!field || signal.aborted || request.aborted || state.value!==expected || expected[field] || storageFailure.value)return false
      if(!await applyResult({kind:'image',result:field,text:''},image,request))return false
      if(typeof state.value?.artCount==='number' && key==='book')edit('artCount',keys.filter(k=>state.value?.[k]).length)
      expected=state.value!
      return true
    }}
    signal.addEventListener('abort',()=>{output.value=undefined},{once:true})
  } catch { if (!signal.aborted) ElMessage.error(t('Check the text and illustration on each page.')) }
  finally { openingOutput.value=false }
}

function run(id:string,key:string|undefined,signal:AbortSignal){
  if(id==='publish-book' && key)return publish(key,signal)
}
return {output,publishing,run}
}
