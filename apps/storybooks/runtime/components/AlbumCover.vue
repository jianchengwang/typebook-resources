<template>
  <div ref="slot" class="album-cover">
    <img v-if="url" :src="url" alt="" decoding="async"/>
  </div>
</template>
<script setup lang="ts">
import {ref,watch} from 'vue'
import {useIntersectionObserver} from '@vueuse/core'
import type {AlbumLabel} from '@/utils/storageDirectory'
import {bookCover} from '../utils/storybookStorage'

const props=defineProps<{owner:string;album:AlbumLabel}>()
const slot=ref<HTMLElement>(),visible=ref(false),url=ref('')
useIntersectionObserver(slot,([entry])=>{visible.value=!!entry?.isIntersecting},{rootMargin:'180px'})
watch(()=>[visible.value,props.album,props.owner] as const,async([shown,album,owner],_,onCleanup)=>{
  let current=true
  onCleanup(()=>{current=false})
  url.value=''
  if(!shown||!owner)return
  try{
    const data=await bookCover(owner,album)
    if(current)url.value=data
  }catch{/* A concurrent removal will be reflected on the next refresh. */}
})
</script>
<style scoped>
.album-cover{width:100%;aspect-ratio:4/3;background:var(--tb-hover);border-radius:var(--tb-radius);overflow:hidden}
img{width:100%;height:100%;object-fit:cover}
</style>
