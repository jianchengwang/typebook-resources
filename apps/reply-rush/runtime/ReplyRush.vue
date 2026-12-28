<template>
  <section v-if="scene" class="reply-rush" :data-phase="phase" :data-pack="usingAI?'ai':'built-in'" :data-actor="scene.actor" :data-keys="systemKeys?'native':'arcade'">
    <div class="rr-box">
      <header class="rr-bar">
        <div class="rr-brand"><i aria-hidden="true">↳</i> REPLY <b>RUSH!</b></div>
        <div class="rr-bar-right"><span v-if="usingAI" class="rr-ai-badge" :title="generated?.theme">{{l('AI round','AI 题组','AI セット')}}</span><b class="rr-count">{{ Math.min(round+1,deck.length) }} / {{ deck.length }}</b>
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
            <div v-if="round===0 && ai" class="rr-pack-actions">
              <button class="rr-small rr-ai-trigger" type="button" @click="openAI">{{l('New AI round','AI 出题','AI で出題')}}</button>
              <button v-if="generated" class="rr-small" type="button" @click="switchPack(!usingAI)">{{usingAI?l('Built-in scenes','回到内置题','内蔵問題に戻る'):l('Play AI round','玩 AI 题组','AI セットで遊ぶ')}}</button>
            </div>
            <p v-else class="rr-how">{{l('Choose a line, then type it to send.','选一句，再亲手打出来发送。','返事を選んで、タイプして送ろう。')}}</p>
          </template>

          <template v-else-if="phase==='type'">
            <div class="rr-subhead"><b><i></i>{{l('Type to send','打出这句话','打って返信')}} · {{reply.label}}</b>
              <span v-if="timed" class="rr-time" :class="{low:timeLeft<8}">{{timeLeft}} s</span>
              <button v-else type="button" class="rr-small" @click="backToChoice">{{l('Change reply','换个回法','選び直す')}}</button>
            </div>
            <div class="rr-target" lang="en" dir="ltr" :aria-label="reply.text"><span class="rr-done">{{reply.text.slice(0,typed.length)}}</span><mark>{{cursor===' '?'␣':cursor}}</mark><span>{{reply.text.slice(typed.length+1)}}</span></div>
            <div class="rr-input-row">
              <p v-if="touchGame" class="rr-input rr-draft" lang="en"><span v-if="typed" class="rr-sr-only" :lang="locale">{{l('Reply so far:','已输入：','入力済み：')}}</span><span v-if="typed">{{typed}}</span><span v-else class="rr-draft-hint" :lang="locale">{{l('Tap the keys below','点击下方按键','下のキーをタップ')}}</span></p>
              <input v-else ref="field" class="rr-input" type="text" lang="en" autocomplete="off" autocapitalize="off" autocorrect="off" :spellcheck="false" :inputmode="systemKeys?'text':'none'" :aria-label="l('Type the reply','输入英语回复','英語で返信')" :placeholder="l('Type here…','在这里输入…','ここに入力…')" @input="input" @compositionstart="beginComposition" @compositionend="compositionEnd" @keydown.enter="handleEnter">
              <button class="rr-switch" type="button" @click="switchKeys">{{systemKeys?l('Game keys','游戏键盘','ゲームキー'):l('Device keys','系统键盘','端末キー')}} ⇅</button></div>
            <p class="rr-hint" role="status" :class="{miss:mistake}">{{mistake?l('Try the lit key: ','试试亮着的键：','光っているキー：')+keyName(cursor):reply.gloss}}</p>
            <div v-if="!systemKeys" class="rr-keys" role="group" :aria-label="l('Game keyboard','游戏键盘','ゲームキーボード')">
              <div v-for="(row,i) in rows" :key="i" class="rr-row"><button v-for="k in row" :key="k" type="button" :tabindex="touchGame?undefined:-1" :data-key="k" :class="{lit:k===canonical(cursor),wide:k===' ',del:k==='⌫'}" :aria-label="keyName(k)" @pointerdown="keepFieldFocus" @click="tap(k)">{{k===' '?l('space','空格','空白'):k}}</button></div>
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
        <div v-if="ai" class="rr-pack-actions">
          <button class="rr-small rr-ai-trigger" type="button" @click="openAI">{{l('New AI round','AI 出题','AI で出題')}}</button>
          <button v-if="generated" class="rr-small" type="button" @click="switchPack(!usingAI)">{{usingAI?l('Built-in scenes','回到内置题','内蔵問題に戻る'):l('Play AI round','玩 AI 题组','AI セットで遊ぶ')}}</button>
        </div>
      </article>
    </div>

    <dialog v-if="ai" ref="aiDialog" class="rr-ai-dialog" :aria-labelledby="aiTitle" @cancel="cancelGeneration" @close="dialogClosed">
      <h1 :id="aiTitle">{{l('New AI round','AI 出题','AI で出題')}}</h1>
      <template v-if="model">
        <p class="rr-ai-description">{{l('Pick a theme for three English exchanges. Each has two replies you can try.', '填个主题，生成 3 个英语对话场景，每个场景有两种回法。', 'テーマを指定して、返し方が2つずつある英会話を3問作ります。')}}</p>
        <form @submit.prevent="createRound">
          <label class="rr-ai-field">
            <span>{{l('Theme','主题','テーマ')}}</span>
            <input v-model="theme" autofocus type="text" :maxlength="ai.limit" autocomplete="off" :readonly="generating"
              :placeholder="l('e.g. Getting a table at a café','例如：在咖啡店找座位','例：カフェで席を探す')">
          </label>
          <p class="rr-ai-model"><b>{{model}}</b> · {{l('Only the theme and generation instructions are sent to your provider. Charges may apply.', '只向你配置的模型发送主题和出题要求，供应商可能计费。', 'テーマと出題の指示だけを設定済みモデルに送信します。料金がかかる場合があります。')}}</p>
          <p v-if="generating" class="rr-ai-status" role="status">{{l('Writing three scenes…','正在出题…','問題を作成中…')}}</p>
          <p v-else-if="generationError" class="rr-ai-error" role="alert">{{generationError}}</p>
          <div class="rr-ai-actions">
            <button type="button" class="rr-small" @click="closeAI">{{generating?l('Cancel','取消','キャンセル'):l('Close','关闭','閉じる')}}</button>
            <button type="submit" class="rr-ai-submit" :disabled="generating || !theme.trim()">{{l('Generate','生成题组','作成する')}} <span aria-hidden="true">↗</span></button>
          </div>
        </form>
      </template>
      <template v-else>
        <p class="rr-ai-description">{{l('Set up a personal text model to generate scenes. Built-in scenes are always available without a model.', '配置自己的文本模型后就能 AI 出题。内置题不需要模型，随时可以玩。', '自分のテキストモデルを設定すると問題を作成できます。内蔵問題はモデルなしで遊べます。')}}</p>
        <div class="rr-ai-actions">
          <button type="button" class="rr-small" autofocus @click="closeAI">{{l('Close','关闭','閉じる')}}</button>
          <RouterLink class="rr-ai-submit" to="/profile#providers" @click="closeAI">{{l('Model settings','模型设置','モデル設定')}} ↗</RouterLink>
        </div>
      </template>
    </dialog>
  </section>
  <p v-else role="alert">{{l('This conversation pack has no playable scenes.','这组对话暂时不能开始。','この会話パックはプレイできません。')}}</p>
</template>

<script setup lang="ts">
import {computed,ref,shallowRef,useId,nextTick,onBeforeUnmount,onMounted,watch} from 'vue'
import {useI18n} from '@/i18n'
import {useMediaQuery} from '@vueuse/core'
import ReplyRushPortrait from './ReplyRushPortrait.vue'
import {canonical,matchInput,points,readScenes,runScenes,type Reply,type Scene,type ReplyRushBank} from './engine'
type Locale='en'|'zh-CN'|'ja'
const props=defineProps<{bank:Record<string,unknown>;paused?:boolean;ai?:{
  limit:number;model:()=>string;generate:(theme:string,locale:Locale,signal:AbortSignal)=>Promise<ReplyRushBank>
}}>()
const emit=defineEmits<{configuring:[active:boolean]}>()
const {locale}=useI18n()
const l=(en:string,zh:string,ja:string)=>locale.value==='zh-CN'?zh:locale.value==='ja'?ja:en
const run=ref(0),round=ref(0),phase=ref<'choose'|'type'|'sent'|'receipt'|'expired'>('choose')
const generated=shallowRef<{theme:string;scenes:Scene[]}>(),usingAI=ref(false)
const deck=computed(()=>usingAI.value&&generated.value?generated.value.scenes:runScenes(readScenes(props.bank),run.value))
const scene=computed(()=>deck.value[round.value])
const selected=ref(0),reply=computed(()=>scene.value?.options[selected.value])
const typed=ref(''),cursor=computed(()=>reply.value?.text[typed.value.length]||'')
const field=ref<HTMLInputElement>(),advance=ref<HTMLButtonElement>(),composing=ref(false)
const systemKeys=ref(false),timed=ref(false),timeLeft=ref(35),combo=ref(0),misses=ref(0),mistake=ref(false),pulse=ref(0),hit=ref(false),sound=ref(true)
// On touch, game mode has no editable control: inputmode="none" alone is only a hint.
const touch=useMediaQuery('(pointer: coarse)')
const touchGame=computed(()=>touch.value&&!systemKeys.value)
const KEYBOARD_KEY='typebook:reply-rush-keyboard'
const history=ref<Array<{scene:Scene;response:Reply;score:number}>>([]),total=computed(()=>history.value.reduce((s,x)=>s+x.score,0)),lastAward=computed(()=>history.value.at(-1)?.score??0)
const rows=computed(()=>{const punctuation=[...new Set(Array.from(canonical(reply.value?.text||'')).filter(c=>!/[a-z ]/.test(c)))];return [Array.from('qwertyuiop'),Array.from('asdfghjkl'),Array.from('zxcvbnm'),[...punctuation,' ','⌫']]})
const keyName=(k:string)=>k===' '?l('Space','空格','スペース'):k==='⌫'?l('Backspace','退格','削除'):k
const SOUND_KEY='typebook:reply-rush-sound'
const aiTitle=useId(),aiDialog=ref<HTMLDialogElement>()
const theme=ref(''),model=ref(''),generating=ref(false),generationError=ref('')
let generation:AbortController|undefined
async function openAI(){
 if(props.paused||!props.ai||aiDialog.value?.open||!(phase.value==='receipt'||phase.value==='choose'&&round.value===0))return
 model.value=props.ai.model();generationError.value=''
 await nextTick()
 const dialog=aiDialog.value
 if(!dialog||dialog.open||props.paused)return
 dialog.showModal();emit('configuring',true)
}
function cancelGeneration(){
 generation?.abort();generation=undefined;generating.value=false
}
function dialogClosed(){if(!aiDialog.value?.open){cancelGeneration();emit('configuring',false)}}
function closeAI(){cancelGeneration();aiDialog.value?.close()}
function switchPack(enable:boolean){
 if(props.paused||enable&&!generated.value)return
 round.value=0;history.value=[];usingAI.value=enable;backToChoice()
 void nextTick(()=>{if(!aiDialog.value?.open&&!props.paused)aiDialog.value?.parentElement?.querySelector<HTMLElement>('.rr-choice')?.focus({preventScroll:true})})
}
async function createRound(){
 if(!props.ai||!aiDialog.value?.open||props.paused||generating.value||!model.value||!theme.value.trim())return
 if(model.value!==props.ai.model()){
   model.value=props.ai.model()
   generationError.value=l('The configured model changed. Review it and try again.','模型配置已变更，请核对后重试。','設定済みモデルが変わりました。確認して再試行してください。')
   return
 }
 const topic=theme.value.trim(),controller=new AbortController(),timeout=AbortSignal.timeout(90000)
 generation=controller;generating.value=true;generationError.value=''
 try{
   const signal=AbortSignal.any([controller.signal,timeout])
   const bank=await props.ai.generate(topic,locale.value,signal)
   signal.throwIfAborted()
   if(generation!==controller||controller.signal.aborted||!aiDialog.value?.open||props.paused)return
   const scenes=readScenes(bank)
   if(scenes.length!==3)throw Object.assign(new Error('Invalid AI round.'),{code:'INVALID_ROUND'})
   generated.value={theme:topic,scenes}
   closeAI();switchPack(true)
 }catch(error){
   if(generation!==controller||controller.signal.aborted||!aiDialog.value?.open)return
   const code=(error as {code?:string}|null)?.code
   generationError.value=timeout.aborted
     ? l('The model took too long. Try again.','模型响应超时，请重试。','時間がかかりすぎました。再試行してください。')
     : code==='INVALID_THEME'
       ? l('Use a short, single-line theme.','请输入一行简短主题。','テーマを短い一行で入力してください。')
       : code==='INVALID_ROUND'
         ? l('The model did not return three playable scenes. Try again.', '模型没有返回 3 个可玩的场景，请重试。', 'プレイできる問題が3問そろいませんでした。再試行してください。')
         : l('Generation failed. Check your model settings and try again.', '出题失败，请检查模型配置后重试。', '出題できませんでした。モデル設定を確認して再試行してください。')
 }finally{
   if(generation===controller){generation=undefined;generating.value=false}
 }
}
let ticker:ReturnType<typeof setInterval>|undefined,fx:ReturnType<typeof setTimeout>|undefined,last=0,remaining=35000,transit=0,ctx:AudioContext|undefined
function clickSound(sent=false){
  if(!sound.value||!ctx||ctx.state!=='running')return
  // Single, very short original percussive UI ticks, no recordings or music.
  try{const o=ctx.createOscillator(),g=ctx.createGain(),t=ctx.currentTime;o.type=sent?'sine':'triangle';o.frequency.setValueAtTime(sent?830:320,t);o.frequency.exponentialRampToValueAtTime(sent?530:170,t+.04);g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(sent?.065:.026,t+.004);g.gain.exponentialRampToValueAtTime(.0001,t+(sent?.12:.045));o.connect(g);g.connect(ctx.destination);o.start(t);o.stop(t+.15);o.onended=()=>{o.disconnect();g.disconnect()}}catch{/* audio is optional */}
}
function unlockSound(preview=false){
 if(!sound.value)return
 try{
   ctx??=new AudioContext()
   if(ctx.state==='running'){if(preview)clickSound();return}
   void ctx.resume().then(()=>{if(preview)clickSound()},()=>{})
 }catch{/* Audio support and autoplay permissions vary. */}
}
function toggleSound(){
 sound.value=!sound.value
 try{localStorage.setItem(SOUND_KEY,sound.value?'on':'off')}catch{/* Keep this session's choice. */}
 if(sound.value)unlockSound(true)
}
function focusField(){field.value?.focus({preventScroll:true})}
function choose(index:number){
 if(props.paused||!scene.value?.options[index])return
 unlockSound();transit++;selected.value=index;phase.value='type';typed.value='';combo.value=0;misses.value=0;mistake.value=false;composing.value=false;hit.value=false;remaining=35000;timeLeft.value=35;last=performance.now()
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
watch(()=>props.paused,paused=>{syncClock();if(paused)closeAI()})
watch(field,el=>{if(el)el.value=typed.value},{flush:'post'})
function restoreKeyboard(){
 systemKeys.value=false
 if(touch.value)try{systemKeys.value=localStorage.getItem(KEYBOARD_KEY)==='native'}catch{/* Use game keys for this session. */}
}
watch(touch,restoreKeyboard)
onMounted(()=>{restoreKeyboard();try{sound.value=localStorage.getItem(SOUND_KEY)!=='off'}catch{/* Sound stays on by default. */}last=performance.now();ticker=setInterval(tick,150);document.addEventListener('visibilitychange',syncClock)})
onBeforeUnmount(()=>{cancelGeneration();emit('configuring',false);transit++;clearInterval(ticker);clearTimeout(fx);document.removeEventListener('visibilitychange',syncClock);if(ctx)void ctx.close().catch(()=>{})})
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
function fromField(e:Event){return !touchGame.value&&e.currentTarget===field.value}
function input(e:Event){if(fromField(e)&&!(e as InputEvent).isComposing&&!composing.value)apply((e.target as HTMLInputElement).value)}
function beginComposition(e:CompositionEvent){if(fromField(e))composing.value=true}
function compositionEnd(e:CompositionEvent){composing.value=false;if(fromField(e))apply((e.target as HTMLInputElement).value)}
function keepFieldFocus(e:PointerEvent){if(!touchGame.value)e.preventDefault()}
function tap(k:string){if(!composing.value){unlockSound();apply(k==='⌫'?typed.value.slice(0,-1):typed.value+k)}}
function handleEnter(e:KeyboardEvent){if(e.isComposing||composing.value)return;e.preventDefault()}
function switchKeys(){
 if(props.paused||phase.value!=='type')return
 systemKeys.value=!systemKeys.value
 const el=field.value
 if(touch.value){
   try{localStorage.setItem(KEYBOARD_KEY,systemKeys.value?'native':'arcade')}catch{/* Keep this session's choice. */}
   if(!systemKeys.value){el?.blur();composing.value=false}
   else{const stamp=transit;void nextTick(()=>{if(stamp===transit&&systemKeys.value)focusField()})}
 }else if(el){el.blur();el.inputMode=systemKeys.value?'text':'none';focusField()}
}
function next(){if(props.paused||phase.value!=='sent')return;transit++;if(round.value+1>=deck.value.length){phase.value='receipt';return}round.value++;backToChoice()}
function again(){transit++;if(!usingAI.value)run.value++;round.value=0;history.value=[];backToChoice()}
</script>
<style scoped src="./game.css"></style>
