<template>
  <div class="trail" :data-phase="phase">
    <header class="trail-top">
      <div><small>{{ l('TYPEBOOK ARCADE','TYPEBOOK 学习游戏','TYPEBOOK アーケード') }}</small><strong>{{ l('Wordblade Trail','词锋冒险','単語ブレード') }}</strong></div>
      <div class="trail-tools">
        <button type="button" :aria-pressed="sound" @click="toggleSound">{{ sound ? l('Sound on','音效开','効果音オン') : l('Sound off','音效关','効果音オフ') }}</button>
        <button v-if="phase==='fight'" type="button" :aria-pressed="paused" @click="togglePause">{{ paused?l('Resume','继续','再開'):l('Pause','暂停','一時停止') }}</button>
        <button v-else-if="phase!=='menu'" type="button" @click="back">{{ l('Word sets','返回词库','単語帳に戻る') }}</button>
      </div>
    </header>
    <div class="trail-arena">
      <canvas ref="canvas" aria-hidden="true"></canvas>
      <div v-if="battle && phase!=='menu'" class="trail-hud">
        <span :aria-label="l('Lives','生命','ライフ')+': '+battle.hearts" class="trail-hearts" :class="{critical:battle.hearts===1}">
          <template v-for="i in HEALTH" :key="i"><span aria-hidden="true">{{ i<=battle.hearts?'♥':'♡' }}</span></template>
        </span>
        <span v-if="battle.stage==='guardian'" class="trail-shields">
          {{ l('Guardian','首领护盾','守護者の盾') }} <b>{{ battle.shield }} / {{ SHIELDS }}</b>
        </span>
        <span v-else>{{ l('Trail','山谷','谷') }} <b>{{ battle.index+1 }} / {{ battle.order.length }}</b></span>
        <span class="trail-points">{{ battle.score }}</span>
      </div>
      <p v-if="battle && phase==='fight' && battle.combo>=2" class="trail-chain">×{{ battle.combo }} {{ l('CHAIN','连击','連続') }}</p>
      <p v-if="paused && phase==='fight'" class="trail-paused">{{ l('Paused','已暂停','一時停止') }}</p>
      <p v-if="phase==='menu'" class="trail-sign">{{ l('TWILIGHT VALLEY','暮光山谷','夕暮れの谷') }}</p>
    </div>

    <section v-if="phase==='menu'" class="trail-console trail-menu">
      <div class="trail-intro">
        <h2>{{ l('Learn first. Then break the shield.','先学词，再破盾。','学んで、盾を壊そう。') }}</h2>
        <p>{{ l('Choose the meaning to strike. Missed words return before the guardian.','选对释义就出招，错词会在首领战前再遇到。','意味を選んで攻撃。間違えた単語は守護者戦の前に再登場します。') }}</p>
      </div>
      <div class="trail-pickers">
        <label>{{ l('Vocabulary set','词库','単語セット') }}
          <select :value="dictionaries.selection.value?.key" @change="choose">
            <optgroup :label="l('Everyday levels','官方日常词库','日常語彙')">
              <option v-for="(theme,i) in dictionaries.themes.value" :key="theme.id" :value="'official:'+theme.id">{{ i+1 }} · {{ theme.name }}</option>
            </optgroup>
            <optgroup v-if="dictionaries.dictionaries.value.length" :label="l('My dictionaries','我的词库','マイ辞書')">
              <option v-for="item in dictionaries.dictionaries.value" :key="item.id" :value="'local:'+item.id">{{ item.name }}</option>
            </optgroup>
            <option v-if="chosenMissing" :value="dictionaries.selection.value?.key" disabled>{{ l('This set is unavailable','这个词库不可用','この辞書は利用できません') }}</option>
          </select>
        </label>
        <label v-if="dictionaries.groups.value.length>1">{{ l('Set group','分组','グループ') }}
          <select :value="dictionaries.part.value" @change="choosePart"><option v-for="(group,i) in dictionaries.groups.value" :key="i" :value="i+1">
            {{ i+1 }} / {{ dictionaries.groups.value.length }} · {{ group.words.length }}
          </option></select>
        </label>
        <label class="trail-switch"><input v-model="relaxed" type="checkbox">{{ l('Relaxed timer','宽松计时','ゆっくりタイマー') }}</label>
      </div>
      <p v-if="dictionaries.loading.value" class="trail-message" role="status">{{ l('Loading the dictionary…','正在读取本地词库…','辞書を読み込み中…') }}</p>
      <p v-else-if="!canPlay" class="trail-message" role="status">{{ l('Choose a set with at least two different English words and meanings.','请选择至少有两个不同英文词和释义的词库。','異なる意味の英単語が2件以上ある辞書を選んでください。') }}</p>
      <div class="trail-actions">
        <button class="trail-primary" type="button" :disabled="disabled || !canPlay" @click="study">{{ l('Learn this set','开始学词','学習開始') }}<span v-if="canPlay"> · {{ deck.length }}</span></button>
        <button v-if="due.length" type="button" :disabled="disabled" @click="start(due)">{{ l('Review due words','复习到期词','復習する') }} · {{ due.length }}</button>
      </div>
      <details class="trail-generate">
        <summary>{{ l('Make a vocabulary set with AI','用 AI 生成词库','AIで単語帳を作る') }}</summary>
        <p>{{ l('Optional. Only your topic is sent to your configured model. A confirmed set is saved in My dictionaries.','可选。只把主题发送给你配置的模型；确认后保存到「我的词库」。','任意。設定済みモデルにテーマだけを送信し、確認後マイ辞書に保存します。') }}</p>
        <div class="trail-topic">
          <input v-model="topic" :aria-label="l('Vocabulary topic','词库主题','テーマ')" :placeholder="l('Example: A school picnic','例如：学校野餐','例：学校のピクニック')" maxlength="160" />
          <button type="button" :disabled="disabled || !topic.trim()" @click="openRequest">{{ l('Review prompt','检查生成提示','指示を確認') }}</button>
        </div>
      </details>
    </section>

    <section v-else-if="phase==='study' && currentStudy" class="trail-console">
      <div class="trail-study-meta"><span>{{ l('Study','预习','学習') }} · {{ studyAt+1 }} / {{ deck.length }}</span><span>{{ dictionaries.game.value?.title }}</span></div>
      <div class="trail-study-card">
        <strong lang="en">{{ currentStudy.word }}</strong>
        <p>{{ currentStudy.clue }}</p>
        <blockquote v-if="currentStudy.example" lang="en">{{ currentStudy.example }}</blockquote>
        <button type="button" @click="speak(currentStudy.word)">{{ l('Hear word','听单词','単語を聞く') }}</button>
        <button v-if="currentStudy.example" type="button" @click="speak(currentStudy.example)">{{ l('Hear example','听例句','例文を聞く') }}</button>
        <p v-if="audioError" class="trail-message" role="status">{{ t(audioError) }}</p>
      </div>
      <div class="trail-actions">
        <button type="button" :disabled="!studyAt" @click="nextStudy(-1)">{{ l('Previous','上一词','前へ') }}</button>
        <button v-if="studyAt+1<deck.length" class="trail-primary" type="button" @click="nextStudy(1)">{{ l('Next word','下一词','次の単語') }}</button>
        <button v-else class="trail-primary" type="button" @click="start()">{{ l('Enter the valley','进入战斗','谷へ進む') }}</button>
      </div>
    </section>

    <section v-else-if="phase==='fight' && activeWord && battle" class="trail-console trail-fight">
      <div class="trail-timer" aria-hidden="true"><i :style="{transform:'scaleX('+fraction+')'}"></i></div>
      <div class="trail-question">
        <div>
          <small>{{ battle.stage==='guardian' ? l('Break a shield with a correct answer','答对击破一层护盾','正解して盾を破ろう') : l('Pick the meaning','选择释义','意味を選ぶ') }}</small>
          <h2 ref="question" tabindex="-1" lang="en">{{ activeWord.word }}</h2>
        </div>
        <button type="button" :disabled="paused" @click="speak(activeWord.word)">{{ l('Listen','听发音','音声') }}</button>
        <span class="trail-time">{{ leftSeconds }}s</span>
      </div>
      <div class="trail-answers">
        <button v-for="(id,i) in options.ids" :key="i" type="button" :aria-disabled="paused || !!battle.feedback"
          :class="{correct:battle.feedback && i===options.correct, wrong:battle.feedback && !battle.feedback.right && i===battle.feedback.choice}"
          @click="answer(i)">
          <kbd>{{ i+1 }}</kbd><span>{{ battle.deck[id].clue }}</span>
        </button>
      </div>
      <p class="trail-message" aria-live="polite">{{ feedbackText || (paused ? l('Resume when ready.','准备好再继续。','準備ができたら再開。') : '') }}</p>
    </section>

    <section v-else-if="phase==='result' && battle" class="trail-console trail-result">
      <div class="trail-grade">{{ rank }}</div>
      <div><h2 ref="resultHeading" tabindex="-1">{{ battle.done==='victory'?l('Guardian defeated!','护盾击破！','守護者を倒した！'):l('The valley held its ground.','山谷试炼结束','谷の冒険はここまで') }}</h2>
        <p>{{ l('Score','得分','得点') }} <b>{{ battle.score }}</b> · {{ l('Accuracy','正确率','正答率') }} {{ accuracy }}% · {{ l('Best chain','最高连击','最高連続') }} {{ battle.bestChain }}</p></div>
      <ul v-if="battle.missed.length"><li v-for="index in battle.missed" :key="index"><strong lang="en">{{ battle.deck[index].word }}</strong> · {{ battle.deck[index].clue }}</li></ul>
      <div class="trail-actions">
        <button v-if="battle.missed.length" class="trail-primary" type="button" @click="start(battle.missed)">{{ l('Retry missed words','重练错词','間違えた単語を練習') }}</button>
        <button type="button" @click="start()">{{ l('Play again','再战一局','もう一度') }}</button>
        <button type="button" @click="back">{{ l('Choose a set','换词库','単語帳を選ぶ') }}</button>
      </div>
    </section>
    <PageModelAction v-if="request" :request="request" :apply="useGenerated" @close="request=undefined" />
  </div>
</template>
<script setup lang="ts">
import {computed,nextTick,onBeforeUnmount,onMounted,ref,shallowRef,watch} from 'vue'
import {useI18n} from '@/i18n'
import {useActivityLanguage} from '@/composables/useActivityLanguage'
import {useGameDictionaries} from '@/composables/useGameDictionaries'
import {useYukiTTSPlayback} from '@/composables/useYukiTTSPlayback'
import {useVocabularyReview} from '@/composables/useVocabularyReview'
import {localSettings,localProfileSnapshot} from '@/utils/localDatabase'
import {localRepository} from '@/utils/localRepository'
import type {PageRequest} from '@/utils/pageActivities'
import type {PageState} from '@/utils/pageProgress'
import type {AppEntry} from '@/utils/appLibrary'
import PageModelAction from '@/components/artifacts/PageModelAction.vue'
import {advanceTrail,HEALTH,newTrailBattle,planReview,planTrailReview,seconds,SHIELDS,strike,target,trailGeneratedDeck,trailOptions,type TrailBattle} from './rules'
import {createTrailScene} from './scene'

const emit=defineEmits<{ fighting:[active:boolean] }>()
const props=defineProps<{app:AppEntry; state?:PageState; disabled:boolean; save:(key:string,value:unknown)=>void}>()
const {locale,t}=useI18n()
const {language}=useActivityLanguage()
const l=(en:string,zh:string,ja:string)=>locale.value==='zh-CN'?zh:locale.value==='ja'?ja:en
const owner=localProfileSnapshot().id
const preference='typebookApp:'+props.app.id+':word-trail:'+owner
const defaultSlot='official:850102:1'
const seed=()=>{try{return localSettings.getItem(preference)||defaultSlot}catch{return defaultSlot}}
const selected=ref(seed())
const dictionaries=useGameDictionaries(computed(()=>true),computed(()=>selected.value),()=>locale.value,()=>language())
const deck=computed(()=>dictionaries.game.value?.words??[])
const canPlay=computed(()=>deck.value.length>=2&&new Set(deck.value.map(word=>word.clue.toLowerCase())).size>=2)
const chosenMissing=computed(()=>dictionaries.selection.value?.kind==='local' && !dictionaries.dictionaries.value.some(item=>item.id===dictionaries.selection.value?.id))
function select(slot:string){
  selected.value=slot
  try{localSettings.setItem(preference,slot)}catch{ /* use the current session */ }
}
function choose(event:Event){
  const value=(event.target as HTMLSelectElement).value
  if([...dictionaries.themes.value.map(item=>'official:'+item.id),...dictionaries.dictionaries.value.map(item=>'local:'+item.id)].includes(value))
    select(value+':1')
}
function choosePart(event:Event){
  const value=Number((event.target as HTMLSelectElement).value)
  if(Number.isInteger(value)&&dictionaries.selection.value&&dictionaries.groups.value[value-1])select(dictionaries.selection.value.key+':'+value)
}
const {toggleSpeak:speak,stopSpeaking,error:audioError}=useYukiTTSPlayback()
const {record}=useVocabularyReview(owner)
const phase=ref<'menu'|'study'|'fight'|'result'>('menu'), paused=ref(false), relaxed=ref(false), sound=ref(false)
watch(phase,value=>emit('fighting',value==='fight'))
onBeforeUnmount(()=>emit('fighting',false))
const studyAt=ref(0), currentStudy=computed(()=>deck.value[studyAt.value])
const due=computed(()=>planReview(props.state?.trailReview,deck.value))
const battle=shallowRef<TrailBattle>()
const activeWord=computed(()=>battle.value?.deck[target(battle.value)])
const options=shallowRef<{ids:number[];correct:number}>({ids:[],correct:0})
const canvas=ref<HTMLCanvasElement>(),question=ref<HTMLElement>(),resultHeading=ref<HTMLElement>()
const time=ref(0),limit=ref(1),leftSeconds=computed(()=>Math.ceil(time.value/1000)),fraction=computed(()=>time.value/limit.value)
const accuracy=computed(()=>battle.value?.total?Math.round(100*battle.value.correct/battle.value.total):0)
const rank=computed(()=>battle.value?.done==='victory' ? accuracy.value>=90 ? 'S' : accuracy.value>=75 ? 'A' : 'B' : accuracy.value>=70 ? 'B' : 'C')
const feedbackText=computed(()=>{
  const feedback=battle.value?.feedback
  if(!feedback || !activeWord.value)return ''
  return feedback.right ? l('Strike!','命中！','命中！') : (feedback.late ? l('Time is up','时间到','時間切れ') : l('Hit taken','被反击','反撃を受けた'))+' · '+activeWord.value.clue
})
function back(){phase.value='menu';paused.value=false;battle.value=undefined;void stopSpeaking();void dictionaries.readLocals()}
function study(){if(!canPlay.value||props.disabled)return;studyAt.value=0;phase.value='study';void stopSpeaking()}
function nextStudy(step:number){studyAt.value+=step;void stopSpeaking()}
function start(targets?:number[]){
  if(!canPlay.value||props.disabled)return
  battle.value=newTrailBattle(deck.value,targets)
  if(!battle.value.order.length)return
  void stopSpeaking()
  phase.value='fight';paused.value=false
  prepare()
  void nextTick(()=>question.value?.focus({preventScroll:true}))
}
function prepare(){
  const state=battle.value
  if(!state)return
  options.value=trailOptions(state.deck,target(state))
  limit.value=seconds(state,relaxed.value);time.value=limit.value
  last=performance.now();impact=0
}
function togglePause(){
  if(phase.value!=='fight'||battle.value?.feedback)return
  paused.value=!paused.value;last=performance.now()
}
function pause(){if(phase.value==='fight'&&!battle.value?.feedback)paused.value=true}
let engine:AudioContext|undefined
function toggleSound(){
  if(!engine&&window.AudioContext)engine=new AudioContext()
  sound.value=!!engine&&!sound.value
  if(sound.value)void engine?.resume().catch(()=>{})
}
function effect(right:boolean){
  if(!engine||!sound.value||engine.state!=='running')return
  const at=engine.currentTime,osc=engine.createOscillator(),gain=engine.createGain()
  osc.type=right?'triangle':'sawtooth'; osc.frequency.setValueAtTime(right?620:102,at)
  osc.frequency.exponentialRampToValueAtTime(right?140:48,at+.15)
  gain.gain.setValueAtTime(.08,at);gain.gain.exponentialRampToValueAtTime(.001,at+.20)
  osc.connect(gain).connect(engine.destination);osc.start();osc.stop(at+.2)
}
function answer(index:number|null){
  const current=battle.value
  if(phase.value!=='fight'||paused.value||!current||current.feedback||props.disabled||
    index!==null&&options.value.ids[index]===undefined)return
  const choice=time.value>0?index:null
  const next=strike(current,choice,options.value.correct,time.value,limit.value)
  if(next===current||!next.feedback)return
  const word=current.deck[target(current)]
  if(current.stage==='trail'){
    record({word:word.word,correct:next.feedback.right,kind:'meaning',translation:word.clue})
    props.save('trailReview',planTrailReview(props.state?.trailReview,word.word,next.feedback.right))
  }
  battle.value=next;impact=0;effect(next.feedback.right)
}
let last=0,impact=0,frame=0,sceneClock=0
let scene:ReturnType<typeof createTrailScene>|undefined
let reduced=false
function loop(now:number){
  const delta=Math.max(0,Math.min(64,now-last));last=now
  let state=battle.value
  if(phase.value==='fight'&&state&&!paused.value&&!props.disabled){
    if(state.feedback){
      impact+=delta
      if(impact>=(state.feedback.right?340:820)){
        const next=advanceTrail(state);battle.value=state=next
        if(next.done){
          phase.value='result'
          void nextTick(()=>resultHeading.value?.focus({preventScroll:true}))
        }else{
          prepare()
          // Keep a moving touch target stable; focus the new word only for
          // keyboard users whose focus was still on the preceding answer.
          if(document.activeElement?.closest('.trail-answers'))void nextTick(()=>question.value?.focus({preventScroll:true}))
        }
      }
    }else{
      time.value=Math.max(0,time.value-delta)
      if(!time.value)answer(null)
    }
  }
  if(!paused.value)sceneClock+=delta
  scene?.({phase:phase.value,boss:state?.stage==='guardian',approach:phase.value==='fight'?1-fraction.value:.13,
    hit:state?.feedback?Math.max(.02,Math.min(1,impact/(state.feedback.right?340:820))):0,correct:!!state?.feedback?.right,
    combo:state?.combo??0,shields:state?.shield??SHIELDS},sceneClock/1000,reduced)
  frame=requestAnimationFrame(loop)
}
function keys(event:KeyboardEvent){
  if(phase.value!=='fight'||event.defaultPrevented||event.repeat||event.isComposing||event.altKey||event.metaKey||event.ctrlKey||
    (event.target as Element)?.closest?.('input,textarea,select,[contenteditable]'))return
  if(event.key==='Escape'||event.key.toLowerCase()==='p'){event.preventDefault();event.stopPropagation();togglePause();return}
  if(/^[1-4]$/.test(event.key)){event.preventDefault();answer(Number(event.key)-1)}
}
function visibility(){if(document.hidden)pause()}
onMounted(()=>{
  reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if(canvas.value)scene=createTrailScene(canvas.value)
  last=performance.now();frame=requestAnimationFrame(loop)
  window.addEventListener('keydown',keys,true);window.addEventListener('blur',pause);document.addEventListener('visibilitychange',visibility)
})
onBeforeUnmount(()=>{
  cancelAnimationFrame(frame); void engine?.close().catch(()=>{});void stopSpeaking()
  window.removeEventListener('keydown',keys,true);window.removeEventListener('blur',pause);document.removeEventListener('visibilitychange',visibility)
})
watch(()=>props.disabled, value=>{if(value)pause()})
const topic=ref(''),request=shallowRef<PageRequest>()
function openRequest(){
  const value=topic.value.trim().slice(0,160)
  if(!value||props.disabled)return
  request.value={kind:'ask',then:'word-trail-deck',label:l('Make a vocabulary set','生成词库','単語帳を作る'),inputs:[value],
    text:'Make 10 beginner English vocabulary entries on the topic below. Each word or short phrase must use only English letters, spaces, apostrophe or hyphen, max 24 characters. Give an unambiguous, short meaning in '+language()+' and an original natural English example of at most 120 characters. No duplicate words or meanings. Output only JSON {"title":"short title","words":[{"word":"apple","clue":"a round fruit","example":"I eat an apple."}]}. Topic: '+JSON.stringify(value)}
}
let saving=false
async function useGenerated(req:PageRequest,raw:string,signal:AbortSignal){
  if(req!==request.value||saving||signal.aborted||props.disabled||localProfileSnapshot().id!==owner)return false
  const deck=trailGeneratedDeck(raw,language())
  if(!deck)return false
  saving=true
  try{
    const saved=await localRepository.save('dicts',null,{name:deck.title,word_dict:deck.words,difficulty:'easy'},undefined,owner)
    if(signal.aborted||localProfileSnapshot().id!==owner)return false
    await dictionaries.readLocals()
    if(signal.aborted||localProfileSnapshot().id!==owner)return false
    select('local:'+saved.id+':1')
    return true
  }catch{return false}
  finally{saving=false}
}
</script>
<style scoped>
.trail{height:100%;overflow:auto;overscroll-behavior:contain;background:#121b30;color:#f3f4ff;padding:clamp(.42rem,2vw,1.1rem);font-family:system-ui,sans-serif;scrollbar-color:#727c9c #172139;}
.trail>*{max-width:54rem;margin-inline:auto}
.trail[data-phase=fight]{display:flex;flex-direction:column;}
.trail[data-phase=fight]>:is(.trail-top,.trail-console){flex:none;width:100%;}
.trail[data-phase=fight]>.trail-arena{width:100%;flex:1 0 clamp(148px,26dvh,275px);max-height:min(54dvh,465px);}
.trail-top{display:flex;justify-content:space-between;align-items:center;gap:.6rem;padding:0 .2rem .65rem;}
.trail-top small{display:block;font-size:.64rem;font-weight:800;letter-spacing:.15em;color:#addbd7;}
.trail-top strong{font-size:clamp(1.02rem,3vw,1.45rem);line-height:1.15;display:block}
.trail-tools{display:flex;align-items:center;gap:.35rem;}
button,select,input:not([type=checkbox]){color:#f1f3fb;border:1px solid #6a7593;background:#2a3654;border-radius:.7rem;
  padding:.47rem .74rem;min-height:44px;line-height:1.26;box-sizing:border-box}
button{font-weight:650;cursor:pointer}button:not(:disabled):not([aria-disabled=true]):hover{background:#38486c;}
button:not(:disabled):not([aria-disabled=true]):active{transform:translateY(1px)}
button:disabled{opacity:.52;cursor:default}
button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible,h2:focus-visible{outline:2px solid #ffdf96;outline-offset:2px}
.trail-tools button{font-size:.77rem;min-height:36px;padding:.36rem .53rem}
.trail-arena{height:clamp(172px,37dvh,340px);position:relative;overflow:hidden;border:1px solid #65759a;border-radius:1.07rem;background:#334471}
canvas{display:block;position:absolute;inset:0;width:100%;height:100%}
.trail-hud{position:absolute;top:.6rem;left:.55rem;right:.55rem;display:flex;justify-content:space-between;align-items:center;gap:.3rem;
  color:#f5f4fb;font-size:.83rem;font-variant-numeric:tabular-nums;}
.trail-hud>span,.trail-sign,.trail-paused{display:inline-flex;gap:.24rem;align-items:center;padding:.3rem .56rem;border:1px solid #8295af;
  background:#16243adf;border-radius:.63rem}
.trail-hud .trail-hearts{color:#ff9a9f;font-size:1.05rem;padding:.15rem .46rem;gap:.16rem}
.trail-hearts.critical{border-color:#ffd2ab}
.trail-hud .trail-shields{color:#b9f8fa}
.trail-points{font-weight:800;color:#ffe5a1}
.trail-chain{position:absolute;display:block;top:3rem;right:.8rem;color:#ffe190;font-size:clamp(.85rem,3vw,1.3rem);font-weight:900;
  text-shadow:1px 2px #37263a;margin:0}
.trail-sign,.trail-paused{position:absolute;left:.7rem;bottom:.65rem;margin:0;color:#ffedbe;font-weight:800;letter-spacing:.10em;font-size:.72rem}
.trail-paused{left:50%;bottom:50%;transform:translate(-50%,50%);font-size:1rem;}
.trail-console{background:#202b45;border:1px solid #576587;border-radius:1rem;margin-block-start:.55rem;padding:clamp(.65rem,3vw,1.1rem)}
.trail-intro h2,.trail-result h2{margin:0;color:#ffe6aa;line-height:1.19;font-size:clamp(1.18rem,3vw,1.6rem)}
.trail-intro p,.trail-generate p,.trail-result p{color:#d4daed;margin:.34rem 0 .62rem;font-size:.88rem}
.trail-pickers{display:flex;align-items:end;gap:.55rem;flex-wrap:wrap;margin:.6rem 0}
.trail-pickers label{display:grid;gap:.22rem;min-width:0;flex:1 1 10rem;color:#dce5f7;font-size:.78rem;font-weight:660}
.trail-pickers label.trail-switch{display:flex;gap:.4rem;align-items:center;justify-content:flex-end;flex:0 0 auto;min-height:44px}
select,input:not([type=checkbox]){font-size:16px;max-width:100%;min-width:0;}
.trail-switch input{accent-color:#ffd78b}
.trail-actions{display:flex;gap:.45rem;flex-wrap:wrap;margin:.55rem 0 .15rem}
.trail-primary{color:#29243b;background:#ffdc91;border-color:#ffeab8;}
button.trail-primary:not(:disabled):hover{background:#ffebbd}
.trail-message{margin:.37rem 0 0;font-size:.84rem;color:#edf2fc;min-height:1.12rem}
.trail-generate{border-top:1px solid #596683;padding-top:.45rem;margin-top:.65rem;font-size:.85rem}
.trail-generate summary{cursor:pointer;color:#d0eeee;min-height:36px;padding-top:.36rem}
.trail-topic{display:flex;gap:.42rem;align-items:stretch}
.trail-topic input{flex:1}
.trail-study-meta{display:flex;justify-content:space-between;gap:.42rem;font-size:.78rem;color:#c8d5ef;margin-bottom:.55rem}
.trail-study-card{background:#192840;border:1px solid #586d87;padding:.66rem clamp(.5rem,2vw,1.1rem);border-radius:.8rem;}
.trail-study-card strong{display:block;color:#ffdf95;font-size:clamp(1.5rem,5vw,2.35rem);overflow-wrap:anywhere}
.trail-study-card p{margin:.2rem 0 .4rem}
.trail-study-card blockquote{margin:.38rem 0 .6rem;border-inline-start:2px solid #7eacb1;padding-inline-start:.56rem;color:#d5e4f7}
.trail-study-card button{min-height:37px;font-size:.79rem;margin-inline-end:.33rem}
.trail-timer{height:5px;background:#3e4d6a;border-radius:8px;overflow:hidden;margin-bottom:.42rem}
.trail-timer i{display:block;height:inherit;background:#ffd78f;transform-origin:left;}
.trail-question{display:flex;gap:.5rem;align-items:center;margin-bottom:.5rem}
.trail-question>div{flex:1;min-width:0}.trail-question small{color:#d5def5;font-size:.7rem;display:block}
.trail-question h2{color:#ffdf9d;font-size:clamp(1.5rem,5vw,2.1rem);line-height:1.13;margin:0;overflow-wrap:anywhere}
.trail-question button{min-height:36px;font-size:.74rem}
.trail-time{font-variant-numeric:tabular-nums;margin-inline:.14rem;color:#ffe4a7;font-size:.85rem}
.trail-answers{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.44rem;}
.trail-answers button{display:flex;gap:.42rem;align-items:center;text-align:start;min-height:3.25rem;line-height:1.26;font-size:.9rem;overflow-wrap:anywhere;}
.trail-answers button[aria-disabled=true]{cursor:default}
.trail-answers button.correct{background:#255a51;border-color:#7ee1bd}
.trail-answers button.wrong{background:#69394a;border-color:#f197a8}
.trail-answers kbd{border:1px solid #9eafca;border-radius:.38rem;padding:.15rem .32rem;flex:none;color:#e3eaff;font-size:.71rem;}
.trail-result{display:grid;grid-template-columns:auto minmax(0,1fr);gap:.45rem .7rem;align-items:center;}
.trail-grade{display:grid;place-items:center;background:#eebd77;color:#312440;font-size:2rem;font-weight:950;width:3.1rem;height:3.1rem;border-radius:.85rem;}
.trail-result ul,.trail-result .trail-actions{grid-column:1/-1;margin:.3rem 0}
.trail-result ul{padding-inline-start:1.16rem;color:#d8e4f7;font-size:.88rem;line-height:1.55;overflow-wrap:anywhere}
@media(max-width:540px){
  .trail-arena{height:clamp(154px,31dvh,278px)}
  .trail-console{padding:.58rem}
  .trail-intro p,.trail-generate p{font-size:.82rem}
  .trail-answers button{min-height:3rem;padding:.45rem;font-size:.82rem}
}
@media(max-height:500px){
  .trail-arena{height:clamp(100px,31dvh,155px)}
}
@media(prefers-reduced-motion:reduce){button:active{transform:none}}
</style>
