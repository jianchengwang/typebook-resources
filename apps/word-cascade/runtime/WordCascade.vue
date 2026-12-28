<template>
  <section class="cascade" :data-phase="board.length?'play':'menu'">
    <div class="garden">
      <header><div><small>FIELD NOTES &nbsp; / &nbsp; 01</small><h1>{{ l('Word Cascade','单词消消乐','ことばの花畑') }}</h1></div>
        <div class="garden-tools">
          <button class="round sound-toggle" type="button" :aria-pressed="sound"
            :aria-label="l('Game sound effects','游戏音效','ゲームの効果音')" @click="toggleSound">
            <span aria-hidden="true">{{ sound ? '◖))' : '◖×' }}</span>
            {{ sound ? l('Sound on','音效开','効果音オン') : l('Sound off','音效关','効果音オフ') }}
          </button>
          <button v-if="board.length" class="round" type="button" :aria-label="l('Word sets','更换词库','辞書選択')" @click="back">☷</button>
        </div>
      </header>
      <template v-if="!board.length">
        <div class="intro"><div class="demo" aria-hidden="true"><i>l</i><i>e</i><i>a</i><i>f</i></div>
          <h2>{{ l('Grow words, one letter at a time.','连成一个词，收获一簇字母。','文字をつないで、単語を収穫。') }}</h2>
          <p>{{ l('Connect neighbouring letters, then release to harvest. Find words from your set or discover other everyday words. No timer.','滑过相邻字母，拼出单词后松手消除。可以找本局词，也可以发现其他常用英语单词。不计时。','隣り合う文字をつないで収穫。選んだ組の単語だけでなく、ほかの一般的な単語も見つけられます。時間制限なし。') }}</p></div>
        <h3 class="source-title">{{ l('Choose a word set','选择本局词库','単語セットを選択') }}</h3>
        <GameVocabularyPicker :selected="d.selection.value?.key||''" :themes="d.themes.value" :locals="d.dictionaries.value" :locals-failed="d.localsFailed.value" @choose="slot=$event+':1'" @refresh="d.readLocals"/>
        <label v-if="d.groups.value.length>1" class="part">{{l('Set','分组','グループ')}} <select :value="d.part.value" @change="part"><option v-for="(g,i) in d.groups.value" :key="i" :value="i+1">{{g.title}} · {{g.words.length}}</option></select></label>
        <button type="button" class="start" :disabled="!deck.length" @click="start">{{l('Enter the garden','进入字母花圃','花畑に入る')}} <span>↗</span></button>
        <p class="caption">{{ d.loading.value?l('Loading…','正在加载…','読み込み中…'):deck.length?l('Words in this set','本关词数','この組の単語')+' · '+deck.length:l('Choose a set with English words of 2–10 letters.','请选择有 2–10 个英文字母单词的分组。','英字2～10文字の単語がある組を選んでください。') }}</p>
        <p class="caption">{{l('The set guides hints and new letters. Other English words of 3–10 letters can also clear tiles.','本局词库决定提示和补字。其他 3–10 个字母的常用英语单词也能消除。','ヒントと補充文字は選んだ組に準拠。英字3～10文字の一般的な英単語でも消せます。')}} <a href="/licenses/scowl-word-cascade.txt" target="_blank" rel="noopener">SCOWL</a></p>
        <GameVocabularyCredit v-if="d.selection.value?.kind==='official'"/>
        <details class="generate">
          <summary>{{ l('Generate a themed dictionary with AI','用 AI 生成主题词库','AIでテーマ単語帳を作る') }}</summary>
          <p>{{ l('Optional. Only your topic goes to your configured model. Review and save the result to My dictionaries.','可选。仅将主题发送给你配置的模型。检查结果后，可保存到「我的词典」。','任意。テーマのみ設定済みモデルへ送信されます。確認後、マイ辞書へ保存できます。') }}</p>
          <form @submit.prevent="openRequest">
            <input v-model="topic" :aria-label="l('Vocabulary topic','词库主题','単語帳のテーマ')"
              :placeholder="l('Example: a picnic','例如：周末野餐','例：週末のピクニック')" maxlength="160">
            <button class="round" type="submit" :disabled="!topic.trim()">{{ l('Review prompt','检查生成提示','指示を確認') }}</button>
          </form>
        </details>
      </template>
      <template v-else>
        <div class="readout"><div><small>{{l('ON THE VINE','正在拼写','選択中')}}</small><strong lang="en">{{word||'···'}}</strong></div>
          <div class="score"><small>{{l('HARVEST','已收获','収穫')}}</small><b>{{count}}</b></div></div>
        <div ref="grid" class="plot" :aria-label="l('Letter garden','字母花圃','文字の花畑')" @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="cancel" @lostpointercapture="lost" @keydown="key">
          <button v-for="(tile,i) in board" :key="tile.id" :data-index="i" :data-id="tile.id" :tabindex="cursor===i?0:-1" :aria-pressed="path.includes(i)" :aria-label="tile.ch" class="tile" :class="{picked:path.includes(i),hinted:hints.includes(i),mark:i===path[path.length-1],pop:removing.includes(i)}" :style="{'--tone':(tile.ch.charCodeAt(0)%4),'--drop':(drops[tile.id]||0)}" type="button" @click="a11yClick($event,i)" @focus="cursor=i">
            <span>{{tile.ch}}</span><em v-if="hints.includes(i)">{{hints.indexOf(i)+1}}</em></button>
          <svg aria-hidden="true" viewBox="0 0 4 4" preserveAspectRatio="none"><polyline :points="points" fill="none" stroke="#e9af71" stroke-width=".085" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </div>
        <div class="report" role="status" aria-live="polite"><b>{{last?.word}}</b><span>{{message}}</span>
        <button v-if="last" type="button" @click="speak(last.word)" :aria-label="l('Hear word','听单词发音','発音を聞く')">◖))</button></div>
        <div class="actions"><button type="button" @click="hint" :disabled="busy">✧ {{l('Hint','提示','ヒント')}}</button><button type="button" @click="clear" :disabled="(!path.length&&!hints.length)||busy">{{l('Clear','清空','クリア')}}</button><button type="button" @click="commit" :disabled="path.length<2||busy">{{l('Harvest','收词','収穫')}} ↵</button></div>
        <p class="caption">{{l('Drag to collect, or tap letters and press Harvest. Trace back one tile to undo.','滑动后松手收词；也可逐格点选，按「收词」。往回滑一格即可撤回。','なぞって離すか、一文字ずつ選んで「収穫」。一つ戻ると取り消せます。')}}</p>
      </template>
    </div>
    <PageModelAction v-if="request" :request="request" :apply="useGenerated" @close="request=undefined"/>
  </section>
</template>
<script setup lang="ts">
import {defineAsyncComponent,ref,computed,shallowRef,onBeforeUnmount,nextTick} from 'vue'
import {useI18n} from '@/i18n'
import {useActivityLanguage} from '@/composables/useActivityLanguage'
import {useGameDictionaries} from '@/composables/useGameDictionaries'
import GameVocabularyPicker from '@/components/artifacts/GameVocabularyPicker.vue'
import GameVocabularyCredit from '@/components/artifacts/GameVocabularyCredit.vue'
import {useYukiTTSPlayback} from '@/composables/useYukiTTSPlayback'
import {isCascadeEnglish} from '@/utils/cascadeEnglish'
import {createArcadeAudio} from '@/utils/arcadeAudio'
import {localProfileSnapshot} from '@/utils/localDatabase'
import {localRepository} from '@/utils/localRepository'
import {pageModelData,type PageRequest} from '@/utils/pageActivities'
import {cascadeGeneratedDeck,factory,extend,spell,playable,recognize,nextHint,type Clue,type Entry,type Piece} from './engine'
const PageModelAction=defineAsyncComponent(()=>import('@/components/artifacts/PageModelAction.vue'))
const emit=defineEmits<{playing:[active:boolean]}>()
const {locale}=useI18n(),{language}=useActivityLanguage(),{toggleSpeak:speak,stopSpeaking}=useYukiTTSPlayback()
const l=(en:string,zh:string,ja:string)=>locale.value==='zh-CN'?zh:locale.value==='ja'?ja:en
const audio=createArcadeAudio('word-cascade'),sound=ref(audio.enabled)
function toggleSound(){
  audio.setEnabled(!sound.value)
  sound.value=audio.enabled
  if(sound.value)audio.unlock()
}
const owner=localProfileSnapshot().id
const slot=ref('official:850102:1'),topic=ref(''),request=shallowRef<PageRequest>()
function openRequest(){
  const value=topic.value.trim().slice(0,160)
  if(!value||board.value.length||request.value)return
  request.value={kind:'ask',then:'word-cascade-dictionary',label:l('Generate a themed dictionary','生成主题词库','テーマ単語帳を作る'),inputs:[value],
    text:'Make 10 common, distinct English vocabulary entries related to the topic. For a letter grid, each word MUST be a single word of 2–10 lowercase English letters a–z. No spaces, hyphens, proper names or abbreviations. Give each word a short meaning in '+language()+'. Output only JSON {"title":"short title","words":[{"word":"apple","clue":"a round fruit"}]}. Topic: '+JSON.stringify(value)}
}
let saving=false
async function useGenerated(req:PageRequest,raw:string,signal:AbortSignal){
  const current=()=>req===request.value&&!signal.aborted&&!board.value.length&&localProfileSnapshot().id===owner
  if(saving||!current())return false
  const next=cascadeGeneratedDeck(pageModelData(raw),language())
  if(!next)return false
  saving=true
  try{
    const saved=await localRepository.save('dicts',null,{name:next.title,word_dict:next.words,difficulty:'easy'},undefined,owner)
    if(!current())return false
    await d.readLocals()
    if(!current())return false
    slot.value='local:'+saved.id+':1'
    return true
  }catch{return false}
  finally{saving=false}
}
const d=useGameDictionaries(computed(()=>true),computed(()=>slot.value),()=>locale.value,()=>language())
function part(e:Event){if(d.selection.value)slot.value=d.selection.value.key+':'+(e.target as HTMLSelectElement).value}
const deck=computed(()=>playable(d.game.value?.words??[])),active=shallowRef<Entry[]>([])
const game=factory(),board=shallowRef<Piece[]>([]),path=ref<number[]>([]),hints=ref<number[]>([]),cursor=ref(0)
const grid=ref<HTMLDivElement>(),drops=ref<Record<number,number>>({}),removing=ref<number[]>([]),busy=ref(false),count=ref(0),last=ref<Entry>(),message=ref('')
const hintState=shallowRef<{clue:Clue;full:boolean}>()
let lastDeckWord=''
const word=computed(()=>spell(board.value,path.value)),points=computed(()=>path.value.map(i=>(i%4+.5)+','+((i>>2)+.5)).join(' '))
const guide=()=>l('Draw a word or ask for a hint.','找找能连成的单词，也可以点提示。','単語を探そう。ヒントも使えます。')
let timer:ReturnType<typeof setTimeout>|undefined, drag:{id:number,x:number,y:number,dragged:boolean,start:number,box:DOMRect,old:number[]}|undefined
function start(){if(!deck.value.length)return;audio.unlock();active.value=deck.value.slice();board.value=game.fresh(active.value);resetPath();count.value=0;lastDeckWord='';last.value=undefined;message.value=guide();emit('playing',true)}
function back(){clearTimeout(timer);drag=undefined;busy.value=false;removing.value=[];drops.value={};board.value=[];emit('playing',false);void stopSpeaking()}
onBeforeUnmount(()=>{clearTimeout(timer);audio.close();emit('playing',false);void stopSpeaking()})
function discardHint(){hints.value=[];hintState.value=undefined}
function resetPath(){path.value=[];discardHint()}
function clear(){if(hintState.value)message.value=guide();resetPath()}
function hint(){
 if(busy.value)return
 const next=nextHint(board.value,active.value,lastDeckWord,hintState.value)
 if(!next)return
 hintState.value=next;path.value=[];last.value=undefined
 const {entry,path:route}=next.clue
 hints.value=next.full?route:[route[0]]
 message.value=entry.clue+' · '+entry.word.length+' '+l('letters','个字母','文字')
}
function commit(){if(busy.value||path.value.length<2)return
 const found=recognize(word.value,active.value,isCascadeEnglish)
 if(!found){audio.play('wrong');last.value=undefined
  message.value='“'+word.value+'” · '+l('Not found in the English word list or your set.','没在英语词表或本局词库中找到。','英単語リストにも選んだ組にもありません。')
  resetPath();return}
 const {entry,extra}=found,chosen=path.value.slice(),before=board.value
 busy.value=true;removing.value=chosen;count.value++;audio.play(count.value%5===0?'finish':'correct');last.value=entry
 if(!extra)lastDeckWord=entry.word
 const verdict=extra?l('Extra word','额外发现','追加の単語'):entry.clue
 message.value=verdict;discardHint()
 timer=setTimeout(()=>{const r=game.refill(before,chosen,active.value);const prev=new Map(before.map((b,i)=>[b.id,i]))
   drops.value=Object.fromEntries(r.board.map((b,i)=>[b.id,prev.has(b.id)?(i>>2)-(prev.get(b.id)!>>2):r.reshuffled?1:((i>>2)+1)]))
   board.value=r.board;resetPath();removing.value=[];busy.value=false
   if(r.reshuffled)message.value=verdict+' · '+l('New garden: no more words from this set fit.','当前没有可连的本局词，已换新棋盘。','この組の単語が残っていないので花畑を更新。')
   void nextTick(()=>{for(const tile of grid.value?.querySelectorAll<HTMLElement>('.tile')??[]){const n=Number(tile.style.getPropertyValue('--drop'));if(n>0&&!matchMedia('(prefers-reduced-motion: reduce)').matches)tile.animate([{transform:'translateY(-'+Math.min(n,4)*60+'%)',opacity:.4},{transform:'translateY(0)',opacity:1}],{duration:200,easing:'ease-out'})}})
 },135)
}
function point(x:number,y:number,b:DOMRect){const px=(x-b.left)/b.width*4,py=(y-b.top)/b.height*4
 if(px<0||py<0||px>=4||py>=4||Math.abs(px%1-.5)>.41||Math.abs(py%1-.5)>.41)return -1
 return Math.floor(py)*4+Math.floor(px)}
function pick(i:number){if(i<0||busy.value)return;cursor.value=i;const p=extend(path.value,i);if(p!==path.value){if(p.length>path.value.length)audio.play('move');path.value=p}}
function down(e:PointerEvent){if(busy.value||drag||e.button!==0||!grid.value)return;const box=grid.value.getBoundingClientRect(),i=point(e.clientX,e.clientY,box);if(i<0)return
 e.preventDefault();audio.unlock();drag={id:e.pointerId,x:e.clientX,y:e.clientY,dragged:false,start:i,box,old:[...path.value]};grid.value.setPointerCapture(e.pointerId);pick(i)}
function sample(x:number,y:number){if(!drag)return;const dx=x-drag.x,dy=y-drag.y,n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/(drag.box.width/14)))
 for(let k=1;k<=n;k++){const i=point(drag.x+dx*k/n,drag.y+dy*k/n,drag.box);if(i>=0&&i!==drag.start&&!drag.dragged){drag.dragged=true
  if(drag.old.length&&path.value[path.value.length-1]!==drag.start)path.value=[drag.start]}if(i>=0)pick(i)}
 drag.x=x;drag.y=y}
function move(e:PointerEvent){if(drag?.id!==e.pointerId)return;for(const p of e.getCoalescedEvents?.()??[])sample(p.clientX,p.clientY);sample(e.clientX,e.clientY)}
function up(e:PointerEvent){if(drag?.id!==e.pointerId)return;sample(e.clientX,e.clientY);const current=drag;drag=undefined
 if(grid.value?.hasPointerCapture(e.pointerId))grid.value.releasePointerCapture(e.pointerId)
 if(current.dragged&&path.value.length>1)commit()}
function lost(e:PointerEvent){if(drag?.id===e.pointerId)cancel(e)}
function cancel(e:PointerEvent){if(drag?.id===e.pointerId){path.value=drag.old;drag=undefined}}
function a11yClick(e:MouseEvent,i:number){if(e.detail===0){audio.unlock();pick(i)}}
function key(e:KeyboardEvent){if(busy.value)return;const delta:Record<string,[number,number]>={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}
 if(delta[e.key]){e.preventDefault();const [dx,dy]=delta[e.key],i=cursor.value,x=Math.max(0,Math.min(3,i%4+dx)),y=Math.max(0,Math.min(3,(i>>2)+dy));cursor.value=y*4+x;grid.value?.querySelector<HTMLElement>('[data-index="'+cursor.value+'"]')?.focus()}
 else if(e.key==='Backspace'){e.preventDefault();path.value=path.value.slice(0,-1)}
 else if(e.key==='Enter'){e.preventDefault();audio.unlock();if(path.value.length>=2)commit();else pick(cursor.value)}}
</script>
<style scoped>
.cascade{overflow:auto;overscroll-behavior:contain;min-height:0;min-width:0;width:100%;height:100%;background:radial-gradient(ellipse at 20% -20%,#d1e3c1,transparent 65%),#f4f2e5;color:#203f37;font:500 16px/1.5 system-ui,sans-serif}.garden{width:min(100% - 24px,490px);margin:auto;padding:clamp(8px,3vh,25px) 0 20px}.garden *{box-sizing:border-box}.garden header,.readout,.actions,.report{display:flex;align-items:center;justify-content:space-between;gap:8px}.garden small{font:750 10px/1.3 ui-monospace,monospace;letter-spacing:.14em;color:#547366}.garden h1,.garden h2,.garden p{margin:0}.garden h1{font-size:clamp(25px,5vw,35px);letter-spacing:-.045em}.garden-tools{display:flex;flex-shrink:0;align-items:center;gap:6px}.garden .sound-toggle{font-size:12px;padding-inline:8px;white-space:nowrap}.sound-toggle span{display:inline-block;min-width:1.4em;font-weight:800}.source-title{margin:0 0 5px;font-size:14px}.intro{margin:18px 0 14px;padding:20px;background:#234a3e;color:#f3f4dc;border-radius:24px}.intro h2{font-size:21px;margin:14px 0 5px}.intro p{font-size:14px;color:#d1e7d4}.demo{display:flex;gap:7px}.demo i{color:#254739;background:#f9c493;border-radius:10px;width:38px;height:38px;text-align:center;font:700 26px/38px Georgia,serif}.demo i:nth-child(even){transform:translateY(3px)}.garden button,.garden select{font:inherit;cursor:pointer}.garden button:disabled{opacity:.5}.garden button:focus-visible,.garden select:focus-visible{outline:3px solid #c45e1e;outline-offset:2px}.garden :deep(select),.part select{min-height:44px;max-width:100%;border:1px solid #91a497;color:#263d32;background:#fffef6;border-radius:10px;padding:6px}.garden :deep(.vocabulary-picker){display:grid;grid-template-columns:1fr 1fr;gap:10px}.garden :deep(.vocabulary-picker label),.part{display:grid;min-width:0;gap:3px;font-size:13px;color:#34584a}.start,.actions button,.round,.report button{border:1px solid #b4c1ae;border-radius:12px;background:#fffdf1;color:#234437;padding:9px 13px;min-height:44px}.garden .start{margin-top:18px;width:100%;background:#264e40;color:#faffea;display:flex;justify-content:space-between;font-weight:700}.readout{margin:9px 0}.readout strong,.score b{display:block;color:#29483c;font:700 clamp(23px,5vw,30px)/1.15 Georgia,serif;letter-spacing:.04em;min-height:30px}.score{text-align:right}.plot{position:relative;width:min(100%,max(240px,56dvh));aspect-ratio:1;margin:auto;display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:repeat(4,1fr);border-radius:17px;background:#1f463a;touch-action:none;user-select:none;-webkit-user-select:none;isolation:isolate;overflow:hidden}.plot .tile{position:relative;isolation:isolate;margin:3px;min-width:0;border:none;border-radius:clamp(8px,2vw,15px);background:hsl(calc(68 + var(--tone)*8),36%,calc(85% - var(--tone)*3%));color:#254737;padding:0;border-bottom:4px solid #93ac83;font:700 clamp(25px,min(9vw,7vh),48px)/1 Georgia,serif;touch-action:none}.tile span{position:relative;z-index:2}.plot .tile.picked{background:#ffd3a1;color:#452e23;border-color:#c78d58}.plot .tile.hinted:after{content:'';position:absolute;inset:3px;border:2px dashed #92672e;border-radius:inherit}.tile em{position:absolute;top:3px;left:7px;font:700 11px system-ui}.plot .tile.pop{opacity:.35;transform:scale(.87);transition:opacity .13s,transform .13s}.plot svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;opacity:.38}.report{justify-content:flex-start;min-height:53px;font-size:14px}.report b{font:700 19px Georgia,serif}.report b:empty{display:none}.report button{margin-left:auto;white-space:nowrap}.actions button{flex:1}.actions button:last-child{background:#294e41;color:#fff9de}.garden .caption{font-size:12px;color:#526959;margin:8px 0}.round{min-width:44px}.garden :deep(a){color:#245b49}@media(max-height:620px) and (orientation:landscape){.garden{max-width:630px}.plot{float:left;margin:0 16px 6px 0;width:min(48%,55dvh)}.actions{flex-wrap:wrap}.report{align-items:flex-start}}@media(prefers-reduced-motion:reduce){.plot .tile.pop{transition:none;transform:none}}
.generate{margin-top:16px;border-top:1px solid #bccab6;padding-top:6px;font-size:14px}.generate summary{cursor:pointer;display:list-item;min-height:44px;align-content:center;font-weight:700}.generate p{font-size:13px;color:#3c5a4e}.generate form{display:flex;flex-wrap:wrap;gap:7px;margin-top:8px}.generate input{min-width:0;flex:1 1 10em;font:inherit;font-size:16px;color:#263d32;border:1px solid #91a497;border-radius:10px;background:#fffef6;padding:8px;min-height:44px}.generate input:focus-visible,.generate summary:focus-visible{outline:3px solid #c45e1e;outline-offset:2px}
</style>
