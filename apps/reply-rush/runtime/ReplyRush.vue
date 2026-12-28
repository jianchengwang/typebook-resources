<template>
  <section v-if="scene" class="reply-rush" :data-phase="phase" :data-actor="scene.actor" :data-keys="systemKeys?'native':'arcade'">
    <div class="rr-box">
      <header class="rr-bar">
        <div class="rr-brand"><i aria-hidden="true">↳</i> REPLY <b>RUSH!</b></div>
        <div class="rr-bar-right"><b class="rr-count">{{ Math.min(round+1,deck.length) }} / {{ deck.length }}</b>
          <button type="button" class="rr-audio" :aria-pressed="sound" :aria-label="l('Sound effects','音效','効果音')" @click="toggleSound">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h4l5-4v14l-5-4H4z"/><path v-if="sound" d="M16 8q4 4 0 8m3-11q7 7 0 14"/><path v-else d="m17 9 5 6m0-6-5 6"/></svg>
          </button>
        </div>
      </header>

      <template v-if="phase!=='receipt'">
        <div class="rr-stage" :class="{'rr-sent':phase==='sent'}">
          <div class="rr-orbit" aria-hidden="true"></div>
          <div class="rr-location"><i></i>{{ scene.place }}</div>
          <div class="rr-person" :key="scene.id">
            <ReplyRushPortrait :actor="scene.actor" :mood="phase==='sent'?'sent':hit?'hit':'ask'" :pulse="pulse"/>
          </div>
          <div class="rr-dialog" :key="scene.id+':'+(phase==='sent'?'sent':'ask')" aria-live="polite">
            <span class="rr-speaker">{{ scene.name }} <b>↘</b></span>
            <p lang="en">{{phase==='sent'?reply.reaction:scene.prompt}}</p>
            <small>{{phase==='sent'?reply.note:scene.gloss}}</small>
          </div>
          <div v-if="phase==='type'&&combo>=3" class="rr-combo" aria-hidden="true"><b>×{{combo}}</b> {{l('streak','连击','コンボ')}}</div>
          <div v-if="hit" class="rr-fx" :key="pulse" aria-hidden="true">✦</div>
        </div>

        <section class="rr-console" :class="{'rr-typing':phase==='type'}">
          <template v-if="phase==='choose'">
            <div class="rr-subhead"><b><i></i>{{l('Pick your reply','你打算怎么回？','どう返す？')}}</b>
              <button type="button" class="rr-speed" :aria-pressed="timed" @click="timed=!timed">{{timed?l('35s sprint','35 秒挑战','35秒チャレンジ'):l('No timer','不限时','時間制限なし')}} ⇄</button>
            </div>
            <div class="rr-choices"><button v-for="(opt,i) in scene.options" :key="opt.text" type="button" class="rr-choice" @click="choose(i)">
              <span class="rr-letter">{{i===0?'A':'B'}}</span><div><b>{{opt.label}}</b><strong lang="en">{{opt.text}}</strong><small>{{opt.gloss}}</small></div><i aria-hidden="true">↗</i>
            </button></div>
            <p class="rr-how">{{l('Choose a line, then type it to send.','选一句，再亲手打出来发送。','返事を選んで、タイプして送ろう。')}}</p>
          </template>

          <template v-else-if="phase==='type'">
            <div class="rr-subhead"><b><i></i>{{l('Type to send','打出这句话','打って返信')}} · {{reply.label}}</b>
              <span v-if="timed" class="rr-time" :class="{low:timeLeft<8}">{{timeLeft}} s</span>
              <button v-else type="button" class="rr-small" @click="backToChoice">{{l('Change reply','换个回法','選び直す')}}</button>
            </div>
            <div class="rr-target" lang="en" dir="ltr" :aria-label="reply.text"><span class="rr-done">{{reply.text.slice(0,typed.length)}}</span><mark>{{cursor===' '?'␣':cursor}}</mark><span>{{reply.text.slice(typed.length+1)}}</span></div>
            <div class="rr-input-row"><input ref="field" class="rr-input" type="text" lang="en" autocomplete="off" autocapitalize="off" autocorrect="off" :spellcheck="false" :inputmode="systemKeys?'text':'none'" :aria-label="l('Type the reply','输入英语回复','英語で返信')" :placeholder="l('Type here…','在这里输入…','ここに入力…')" @input="input" @compositionstart="composing=true" @compositionend="compositionEnd" @keydown.enter="handleEnter">
              <button class="rr-switch" type="button" @click="switchKeys">{{systemKeys?l('Game keys','游戏键盘','ゲームキー'):l('Device keys','系统键盘','端末キー')}} ⇅</button></div>
            <p class="rr-hint" role="status" :class="{miss:mistake}">{{mistake?l('Try the lit key: ','试试亮着的键：','光っているキー：')+keyName(cursor):reply.gloss}}</p>
            <div v-if="!systemKeys" class="rr-keys" :aria-label="l('Game keyboard','游戏键盘','ゲームキーボード')">
              <div v-for="(row,i) in rows" :key="i" class="rr-row"><button v-for="k in row" :key="k" type="button" tabindex="-1" :data-key="k" :class="{lit:k===canonical(cursor),wide:k===' ',del:k==='⌫'}" :aria-label="keyName(k)" @pointerdown.prevent @click="tap(k)">{{k===' '?l('space','空格','空白'):k}}</button></div>
            </div>
          </template>

          <div v-else-if="phase==='sent'" class="rr-sentbox">
            <div class="rr-subhead"><b><i></i>{{l('Delivered','已送达','送信済み')}} ✓✓</b><strong class="rr-score">+{{lastAward}}</strong></div>
            <p class="rr-green" lang="en">{{reply.text}}</p>
            <button ref="advance" class="rr-next" type="button" @click="next">{{ round+1===deck.length?l('Read your recap','查看本局回执','会話のまとめ'):l('Next message','接下一条消息','次のメッセージ') }} <b>→</b></button>
          </div>
          <div v-else class="rr-expired" role="status"><b>{{l('Time’s up. Try the same line again?','时间到。还用这句再试一次？','タイムアップ。同じ文でもう一度？')}}</b>
            <button type="button" class="rr-next" @click="choose(selected)">{{l('Retry','再试一次','再挑戦')}} ↻</button><button type="button" class="rr-small" @click="timed=false;choose(selected)">{{l('Continue without a timer','改为不限时','時間制限を外す')}}</button>
          </div>
        </section>
      </template>

      <article v-else class="rr-receipt">
        <small>POSTMARK &nbsp; / &nbsp; REPLY RUSH</small><h2>{{l('All replies sent.','本局回执','返信の記録')}}</h2>
        <p class="rr-total">{{total}} <span>PTS</span></p>
        <ol><li v-for="item in history" :key="item.scene.id"><b>{{item.scene.name}} · {{item.response.label}}</b><strong lang="en">{{item.response.text}}</strong><small>{{item.response.gloss}}</small></li></ol>
        <button type="button" class="rr-next" @click="again">{{l('Another shift','再接一组消息','次のセットへ')}} <b>↗</b></button>
      </article>
    </div>
  </section>
  <p v-else role="alert">{{l('This conversation pack has no playable scenes.','这组对话暂时不能开始。','この会話パックはプレイできません。')}}</p>
</template>

<script setup lang="ts">
import {computed,ref,nextTick,onBeforeUnmount,onMounted,watch} from 'vue'
import {useI18n} from '@/i18n'
import ReplyRushPortrait from './ReplyRushPortrait.vue'
import {canonical,matchInput,points,readScenes,runScenes,type Reply,type Scene} from './engine'
const props=defineProps<{bank:Record<string,unknown>;paused?:boolean}>()
const {locale}=useI18n()
const l=(en:string,zh:string,ja:string)=>locale.value==='zh-CN'?zh:locale.value==='ja'?ja:en
const run=ref(0),round=ref(0),phase=ref<'choose'|'type'|'sent'|'receipt'|'expired'>('choose')
const deck=computed(()=>runScenes(readScenes(props.bank),run.value)),scene=computed(()=>deck.value[round.value])
const selected=ref(0),reply=computed(()=>scene.value?.options[selected.value])
const typed=ref(''),cursor=computed(()=>reply.value?.text[typed.value.length]||'')
const field=ref<HTMLInputElement>(),advance=ref<HTMLButtonElement>(),composing=ref(false)
const systemKeys=ref(false),timed=ref(false),timeLeft=ref(35),combo=ref(0),misses=ref(0),mistake=ref(false),pulse=ref(0),hit=ref(false),sound=ref(false)
const history=ref<Array<{scene:Scene;response:Reply;score:number}>>([]),total=computed(()=>history.value.reduce((s,x)=>s+x.score,0)),lastAward=computed(()=>history.value.at(-1)?.score??0)
const rows=computed(()=>{const punctuation=[...new Set(Array.from(canonical(reply.value?.text||'')).filter(c=>!/[a-z ]/.test(c)))];return [Array.from('qwertyuiop'),Array.from('asdfghjkl'),Array.from('zxcvbnm'),[...punctuation,' ','⌫']]})
const keyName=(k:string)=>k===' '?l('Space','空格','スペース'):k==='⌫'?l('Backspace','退格','削除'):k
let ticker:ReturnType<typeof setInterval>|undefined,fx:ReturnType<typeof setTimeout>|undefined,last=0,remaining=35000,transit=0,ctx:AudioContext|undefined
function clickSound(sent=false){
  if(!sound.value||!ctx||ctx.state!=='running')return
  // Single, very short original percussive UI ticks, no recordings or music.
  try{const o=ctx.createOscillator(),g=ctx.createGain(),t=ctx.currentTime;o.type=sent?'sine':'triangle';o.frequency.setValueAtTime(sent?830:320,t);o.frequency.exponentialRampToValueAtTime(sent?530:170,t+.04);g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(sent?.065:.026,t+.004);g.gain.exponentialRampToValueAtTime(.0001,t+(sent?.12:.045));o.connect(g);g.connect(ctx.destination);o.start(t);o.stop(t+.15);o.onended=()=>{o.disconnect();g.disconnect()}}catch{/* audio is optional */}
}
function toggleSound(){sound.value=!sound.value;if(sound.value){try{ctx??=new AudioContext();void ctx.resume().then(()=>clickSound(),()=>{}).catch(()=>{})}catch{sound.value=false}}}
function focusField(){field.value?.focus({preventScroll:true})}
function choose(index:number){
 if(props.paused||!scene.value?.options[index])return
 transit++;selected.value=index;phase.value='type';typed.value='';combo.value=0;misses.value=0;mistake.value=false;composing.value=false;hit.value=false;remaining=35000;timeLeft.value=35;last=performance.now()
 void nextTick(()=>{if(field.value)field.value.value='';focusField()})
}
function backToChoice(){transit++;phase.value='choose';composing.value=false;hit.value=false;mistake.value=false}
function tick(){
 const now=performance.now()
 if(phase.value==='type'&&timed.value&&!props.paused&&!document.hidden){
   remaining-=Math.max(0,now-last);timeLeft.value=Math.max(0,Math.ceil(remaining/1000))
   if(remaining<=0){transit++;composing.value=false;phase.value='expired';field.value?.blur()}
 }
 last=now
}
function syncClock(){last=performance.now()}
watch(()=>props.paused,syncClock)
onMounted(()=>{last=performance.now();ticker=setInterval(tick,150);document.addEventListener('visibilitychange',syncClock)})
onBeforeUnmount(()=>{transit++;clearInterval(ticker);clearTimeout(fx);document.removeEventListener('visibilitychange',syncClock);if(ctx)void ctx.close().catch(()=>{})})
function apply(raw:string){
 if(phase.value!=='type'||props.paused||composing.value)return
 const result=matchInput(reply.value.text,typed.value,raw)
 if(result.wrong){combo.value=0;misses.value++;mistake.value=true}
 else if(result.added){combo.value=result.added===1?combo.value+1:0;mistake.value=false}
 typed.value=result.value
 if(field.value&&field.value.value!==typed.value){field.value.value=typed.value;field.value.setSelectionRange(typed.value.length,typed.value.length)}
 if(result.added){pulse.value++;hit.value=true;clearTimeout(fx);fx=setTimeout(()=>hit.value=false,145);if(!result.done&&combo.value>0&&combo.value%5===0)clickSound()}
 if(result.done){
   history.value.push({scene:scene.value,response:reply.value,score:points(misses.value,timed.value)})
   phase.value='sent';hit.value=false;clickSound(true);const stamp=++transit
   void nextTick(()=>{if(stamp===transit)advance.value?.focus({preventScroll:true})})
 }
}
function input(e:Event){if(!(e as InputEvent).isComposing&&!composing.value)apply((e.target as HTMLInputElement).value)}
function compositionEnd(e:CompositionEvent){composing.value=false;apply((e.target as HTMLInputElement).value)}
function tap(k:string){if(!composing.value)apply(k==='⌫'?typed.value.slice(0,-1):typed.value+k)}
function handleEnter(e:KeyboardEvent){if(e.isComposing||composing.value)return;e.preventDefault()}
function switchKeys(){systemKeys.value=!systemKeys.value;const el=field.value;if(el){el.blur();el.inputMode=systemKeys.value?'text':'none';focusField()}}
function next(){if(props.paused||phase.value!=='sent')return;transit++;if(round.value+1>=deck.value.length){phase.value='receipt';return}round.value++;backToChoice()}
function again(){transit++;run.value++;round.value=0;history.value=[];backToChoice()}
</script>
<style scoped src="./game.css"></style>
