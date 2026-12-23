<template>
  <el-dialog :model-value="true" class="story-output" append-to-body align-center width="min(840px,95vw)"
    :title="book.title || t('Illustrate & export video')" :close-on-click-modal="false" @close="stop(); emit('close')">
    <div class="tools">
      <select v-model="book.orientation" :disabled="running" :aria-label="t('Orientation')">
        <option value="landscape">{{ t('Landscape') }}</option>
        <option value="portrait">{{ t('Portrait (picture and text)') }}</option>
      </select>
      <button v-if="running" class="btn-ghost" @click="stop">{{ t('Cancel') }}</button>
      <button v-else-if="missing.length" class="btn-primary" :disabled="!model || stale" @click="fill">{{ t('Illustrate missing pages ({count})',{count:missing.length}) }}</button>
      <router-link v-if="legacy" :to="{name:'storybooks',params:{slug:app.slug}}">{{ t('Earlier layouts') }}</router-link>
    </div>
    <details v-if="missing.length && model">
      <summary>{{ t('Review prompts for {model} · One paid request per missing page may apply.',{model}) }}</summary>
      <p v-for="i in missing" :key="i">{{ i+1 }} · {{ storyIllustrationPrompt(book,book.pages[i]) }}</p>
    </details>
    <p v-else-if="missing.length">{{ t('Choose an image model in AI model settings.') }}</p>
    <p v-if="failed.length" role="alert">{{ t('Missing illustrations on pages {pages}.',{pages:failed.join(', ')}) }}</p>
    <p v-if="stale" role="alert">{{ t('Changes not saved') }}</p>
    <div class="scenes">
      <button v-for="(page,i) in book.pages" :key="page.id" :aria-pressed="i===index" @click="index=i">
        <img v-if="page.image" :src="page.image" alt="">{{ i+1 }}{{ working===i?' …':'' }}
      </button>
    </div>
    <StorybookSubtitlePreview v-model="book.subtitleMode" :book="book" :page="book.pages[index]" :number="index+1"
      :disabled="running || stale" @review="index=$event" />
  </el-dialog>
</template>
<script setup lang="ts">
import "../theme.css"
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from '@/i18n'
import { imageModelReady, resolveImageProvider } from '@/platform/appModels'
import { generateImages } from '@/platform/appModels'
import type { AppEntry } from '@/utils/appLibrary'
import { storyIllustrationPrompt, type Storybook } from '@/official/storybooks/utils/storybook'
import { readStoryArt } from '@/official/storybooks/utils/storyArt'
import StorybookSubtitlePreview from '@/official/storybooks/components/StorybookSubtitlePreview.vue'

const props=defineProps<{app:AppEntry; draft:Storybook; fields:string[]; stale:boolean; save:(i:number,image:string,signal:AbortSignal)=>Promise<boolean>}>()
const emit=defineEmits<{close:[]}>()
const {t}=useI18n()
const book=ref<Storybook>({...props.draft,orientation:'landscape',subtitleMode:'english'})
const index=ref(0), working=ref(-1), failed=ref<number[]>([]), legacy=ref(false)
const running=computed(()=>working.value>=0)
const missing=computed(()=>book.value.pages.flatMap((p,i)=>!p.image && props.fields[i] ? [i] : []))
const provider=resolveImageProvider()
const model=imageModelReady() && provider?.model
void import('@/official/storybooks/utils/storybookStorage').then(async ({bookStore})=>{
  legacy.value=!!(await bookStore(props.app.id).listStorybookShelf()).length
}).catch(()=>{ /* Older local records are optional. */ })
let controller:AbortController|undefined
function stop(){ controller?.abort() }
onBeforeUnmount(stop)
watch(()=>props.stale,stale=>{if(stale)stop()})
async function fill(){
  if(running.value || !model || props.stale)return
  const {signal}=controller=new AbortController()
  failed.value=[]
  try{
    for(const i of missing.value){
      if(signal.aborted || props.stale)break
      index.value=working.value=i
      const page=book.value.pages[i]
      try{
        const current=resolveImageProvider()
        if(current?.endpoint!==provider?.endpoint || current?.model!==model)throw new Error()
        const result=await generateImages({prompt:storyIllustrationPrompt(book.value,page),portrait:book.value.orientation==='portrait',source:'embedded',signal})
        const image=await readStoryArt(result.images[0],signal)
        if(!await props.save(i,image,signal)){failed.value.push(i+1);break}
        page.image=image
      }catch{if(!signal.aborted)failed.value.push(i+1)}
    }
  }finally{working.value=-1}
}
</script>
<style scoped>
.tools,.scenes{display:flex;align-items:center;flex-wrap:wrap;gap:.5rem;margin-bottom:.75rem}
.tools select,.scenes button{background:var(--tb-card);border:1px solid var(--tb-border);border-radius:.5rem;padding:.45rem .7rem;color:inherit}
.scenes{margin-top:.75rem}
.scenes button{display:flex;align-items:center;gap:.4rem;min-height:2.5rem}
.scenes img{width:2.2rem;height:1.5rem;object-fit:cover;border-radius:4px}
.scenes button[aria-pressed=true]{border-color:var(--tb-accent);color:var(--tb-accent)}
details{max-height:9rem;overflow:auto;color:var(--tb-muted);font-size:.85rem}
summary{cursor:pointer}
details p{margin:.5rem 0;overflow-wrap:anywhere}
</style>
