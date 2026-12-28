// @ts-expect-error This simulation intentionally runs in node tests as well.
import {advance,choose,gateDepth,makeRun,sprintSourceDeck,validateDeck} from './game.mjs'
import type {ArcadeVocabularySource} from '@/utils/officialArcade'
import {createArcadeAudio} from '@/utils/arcadeAudio'
import {track} from './track'
import css from './style.css?inline'

type Item={word:string;meaning:string;example:string;group:number}
type Gate={word:Item;choices:Item[];correct:number}
type Mode='sprint'|'steady'
type Phase='ready'|'running'|'feedback'|'finish'
type Verdict=''|'right'|'wrong'|'late'
type Miss={word:Item;choice?:Item}
type Run={phase:Phase;gates:Gate[];index:number;lane:number;mode:Mode;picked:boolean;remaining:number;duration:number;
  bestChain:number;score:number;chain:number;lives:number;correct:number;wrong:Miss[];verdict:Verdict;distance:number;isReview:boolean}

const copy={
  en:{
    title:'Word Switch Sprint',score:'Score',chain:'Streak',lives:'Lives',pause:'Pause',resume:'Resume',restart:'Restart',
    go:'Start sprint',steady:'Practice pace',newRun:'New sprint',repeat:'Race missed words',
    hint:'← / → or A / D to move · 1, 2, 3 to pick · Tap a lane or swipe · P to pause',
    prompt:'Choose a lane before the gate',intro:'Race the clock',paused:'Race paused',
    introText:'Pick the right meaning before the gate reaches you. The track speeds up; three misses end the run.',
    pauseText:'Your time and lane are held. Resume when you’re ready.',
    pauseLabel:'Pause race',right:'Correct',late:'Too late',wrong:'Wrong lane',correct:'Answer',
    win:'Finish line!',lost:'Run over',missed:'Words to revisit',noMiss:'Every gate correct.',
    missedChoice:'You chose',review:'Missed-word run',counter:'Gate',left:'seconds left',retry:'Play again',choose:'Pick a lane',
    sound:'Sound effects',sources:'Change word source',sourceUnavailable:'Choose a source with three short English words and distinct meanings, or use the built-in deck.',
  },
  'zh-CN':{
    title:'三轨冲刺',score:'得分',chain:'连对',lives:'生命',pause:'暂停',resume:'继续',restart:'重开',
    go:'开始冲刺',steady:'练习速度',newRun:'再跑一轮',repeat:'只跑错词',
    hint:'← / → 或 A / D 换道 · 1 / 2 / 3 选道 · 手机可点按或横滑 · P 暂停',
    prompt:'到门之前，切进正确车道',intro:'抢在门前，选对释义',paused:'比赛已暂停',
    introText:'赛道会越来越快。选错或超时扣一条命，三条命用完就结束。',
    pauseText:'已保留本关时间和车道，准备好再继续。',
    pauseLabel:'暂停比赛',right:'选对了',late:'超时',wrong:'选错了',correct:'正确释义',
    win:'冲过终点！',lost:'本轮结束',missed:'回顾错词',noMiss:'这一轮全对！',
    missedChoice:'你选了',review:'错词冲刺',counter:'第',left:'秒剩余',retry:'再玩一次',choose:'选一条车道',
    sound:'游戏音效',sources:'更换词源',sourceUnavailable:'请选至少有 3 个短英文单词且释义不同的词源，或切回内置词库。',
  },
  ja:{
    title:'英単語レーンラン',score:'スコア',chain:'連続',lives:'残り',pause:'一時停止',resume:'再開',restart:'最初から',
    go:'スタート',steady:'練習ペース',newRun:'もう一度走る',repeat:'苦手語だけ走る',
    hint:'← / → または A / D で移動 · 1 / 2 / 3 で選択 · タップかスワイプ · P で一時停止',
    prompt:'ゲートまでに正しいレーンを選択',intro:'ゲートが来る前に選ぼう',paused:'一時停止中',
    introText:'正しい意味のレーンを選ぼう。コースは加速し、３回間違えると終了します。',
    pauseText:'残り時間とレーンはそのままです。準備ができたら再開できます。',
    pauseLabel:'レースを一時停止',right:'正解',late:'時間切れ',wrong:'不正解',correct:'正しい意味',
    win:'ゴール！',lost:'ラン終了',missed:'復習する語',noMiss:'全問正解！',
    missedChoice:'選んだ意味',review:'苦手語ラン',counter:'ゲート',left:'秒残り',retry:'もう一度',choose:'レーンを選択',
    sound:'ゲーム効果音',sources:'単語の出典を変更',sourceUnavailable:'意味の異なる短い英単語を3つ以上含む資料か、内蔵の単語を選んでください。',
  },
}
export async function bindSprint(doc:Document, deck:Item[], locale:keyof typeof copy, active:()=>boolean, signal:AbortSignal,
  readSource:()=>ArcadeVocabularySource|undefined=()=>undefined, available:()=>boolean=()=>true) {
  const original = doc.querySelector('.sprint-fallback')?.closest<HTMLElement>('main[data-tb="app"]')
  const fallback = original?.querySelector<HTMLElement>('.sprint-fallback')
  const scope=doc.defaultView
  if(!original||!fallback||!scope||signal.aborted||!validateDeck(deck))return false
  // This verified binder runs in the host, not in the preview document.
  // WebKit can stop servicing the sandboxed frame clock after resume/focus.
  // Keep both timestamps and frame scheduling on the same host clock; the
  // iframe visibility and host activity checks still pause the game normally.
  const clockHost=window
  const l=copy[locale]??copy.en
  const audio=createArcadeAudio('word-switch-sprint')
  const el = <K extends keyof HTMLElementTagNameMap>(tag:K,className?:string,text?:string)=>{
    const node=doc.createElement(tag)
    if(className)node.className=className
    if(text)node.textContent=text
    return node
  }
  const button=(text:string,className:string,click:(event:MouseEvent)=>void)=>{
    const node=el('button',className,text);node.type='button'
    node.addEventListener('click',click,{signal})
    return node
  }
  const style=el('style',undefined,css)
  const root=el('main','sprint-root')
  const frame=el('div','sprint-frame')
  const hud=el('header','sprint-hud')
  const branding=el('div');branding.append(el('p','sprint-tag','TYPEBOOK / 03'),el('h1',undefined,l.title))
  const metrics=el('div','sprint-hud-metrics')
  const metricNodes=[l.score,l.chain,l.lives].map(label=>{
    const box=el('p','sprint-metric',label), value=el('strong',undefined,'0')
    box.append(value);metrics.append(box);return value
  })
  const toggle=button(l.pause,'sprint-pause',()=>pauseOrResume())
  toggle.title=l.pauseLabel
  const sound=button('','sprint-sound',()=>{
    audio.setEnabled(!audio.enabled);updateSound()
    if(audio.enabled){audio.unlock();audio.play('move')}
  })
  sound.title=l.sound;sound.setAttribute('aria-label',l.sound)
  function updateSound(){sound.setAttribute('aria-pressed',String(audio.enabled));sound.textContent=audio.enabled?'♪':'×'}
  updateSound()
  metrics.append(sound,toggle);hud.append(branding,metrics)
  const play=el('section','sprint-piece')
  const board=el('div','sprint-board');board.setAttribute('aria-hidden','true')
  const scene=track(board)
  const signs=[0,1,2].map(i=>{const sign=el('div','sprint-gate',String(i+1));board.append(sign);return sign})
  const sign=el('div','sprint-sign')
  const counter=el('p','sprint-counter'), word=el('p','sprint-word');word.lang='en'
  const meter=el('div','sprint-bar'), fill=el('i');meter.append(fill);meter.setAttribute('aria-hidden','true')
  const live=el('p','sprint-sr');live.setAttribute('role','status');live.setAttribute('aria-live','polite');live.setAttribute('aria-atomic','true')
  const status=el('p','sprint-status',l.prompt)
  const timerHead=el('div','sprint-sign-head'), clock=el('span','sprint-clock');clock.setAttribute('aria-hidden','true')
  timerHead.append(counter,clock);sign.append(timerHead,word,meter)
  const controls=el('div','sprint-controls'), paths=el('div','sprint-choices')
  paths.setAttribute('role','group');paths.setAttribute('aria-label',l.choose)
  const choices=[0,1,2].map(i=>{
    const node=button('','sprint-choice',()=>select(i))
    const tag=el('i',undefined,('0'+(i+1))+' / '+['←','•','→'][i]), text=el('span')
    tag.setAttribute('aria-hidden','true');node.append(tag,text);paths.append(node)
    return {node,text}
  })
  controls.append(status,paths,el('p','sprint-note',l.hint))
  const pauseLayer=el('div','sprint-paused');pauseLayer.hidden=true
  const pauseCard=el('div','sprint-menu'), pauseButtons=el('div','sprint-buttons')
  const resumeButton=button(l.resume,'sprint-primary',()=>pauseOrResume())
  pauseButtons.append(resumeButton,button(l.restart,'sprint-secondary',()=>start(run.mode,sessionReview,true)))
  pauseCard.append(el('h2',undefined,l.paused),el('p',undefined,l.pauseText),pauseButtons)
  pauseLayer.append(pauseCard);play.append(sign,board,controls,pauseLayer)
  const launch=el('section','sprint-menu'), launchArt=el('div','sprint-menu-sub','CITY LOOP / 03')
  const startButtons=el('div','sprint-buttons')
  const first=button(l.go,'sprint-primary',()=>start('sprint'))
  const launchMessage=el('p','sprint-source-status');launchMessage.hidden=true;launchMessage.setAttribute('role','status')
  startButtons.append(first,button(l.steady,'sprint-secondary',()=>start('steady')))
  launch.append(launchArt,el('h2',undefined,l.intro),el('p',undefined,l.introText),startButtons,launchMessage,el('p','sprint-note',l.hint))
  const finish=el('section','sprint-finish')
  const endTitle=el('h2'),endHeading=el('p'),missedLabel=el('h3',undefined,l.missed),list=el('ol'),endButtons=el('div','sprint-buttons')
  const restart=button(l.newRun,'sprint-primary',()=>start(run.mode,[],true))
  const review=button(l.repeat,'sprint-secondary',()=>start(run.mode,run.wrong.map(x=>x.word),true))
  const sourceButton=button(l.sources,'sprint-secondary',()=>setup())
  endButtons.append(restart,review,sourceButton);finish.append(endTitle,endHeading,missedLabel,list,endButtons)
  frame.append(hud,play,launch,finish,live);root.append(frame)
  original.hidden=true;original.after(root);doc.head.append(style)
  let currentDeck=deck
  let run=makeRun(deck,'sprint') as Run, paused=false, sessionReview:Item[]=[]
  let last=0, raf=0, displayedLane=1, pointer:{id:number;x:number;y:number}|undefined
  const reduced=scope.matchMedia('(prefers-reduced-motion: reduce)')
  const obs=new ResizeObserver(()=>{scene.resize();paint()})
  obs.observe(board)

  function summary(){
    endTitle.textContent=run.lives?l.win:l.lost
    endHeading.textContent=l.score+' '+run.score+' · '+l.right+' '+run.correct+' / '+(run.index+1)+' · '+l.chain+' '+run.bestChain
    list.replaceChildren(...run.wrong.map(miss=>{
      const item=el('li'), english=el('strong',undefined,miss.word.word);english.lang='en'
      const example=el('span',undefined,miss.word.example);example.lang='en'
      item.append(english,' · '+miss.word.meaning)
      if(miss.word.example)item.append(example)
      item.append(el('span',undefined,miss.choice?l.missedChoice+': '+miss.choice.meaning:l.late))
      return item
    }))
    review.hidden=list.childElementCount===0;list.hidden=review.hidden
    missedLabel.textContent=review.hidden?l.noMiss:l.missed
    live.textContent=endTitle.textContent+' '+endHeading.textContent
    root.scrollIntoView({block:'nearest'});restart.focus({preventScroll:true})
  }
  function paintUI(announce=false){
    const ready=run.phase==='ready', ended=run.phase==='finish'
    launch.hidden=!ready;finish.hidden=!ended;board.hidden=ended;controls.hidden=ready||ended
    toggle.hidden=ready||ended
    toggle.style.visibility=paused?'hidden':'';pauseLayer.hidden=!paused
    controls.inert=paused
    ;[run.score,run.chain,run.lives].forEach((num,i)=>{metricNodes[i].textContent=String(num)})
    const gate=run.gates[run.index]
    sign.hidden=ready||ended;word.textContent=gate.word.word
    counter.textContent=(run.isReview?l.review+' / ':'')+l.counter+' '+(run.index+1)+' / '+run.gates.length
    const isResult=run.phase==='feedback'
    status.textContent=isResult?l[run.verdict as 'right'|'wrong'|'late']+' · '+l.correct+': '+gate.word.meaning:l.prompt
    status.dataset.verdict=run.verdict
    choices.forEach(({node,text},i)=>{
      text.textContent=gate.choices[i].meaning
      node.setAttribute('aria-pressed',String(run.picked&&run.lane===i))
      node.setAttribute('aria-disabled',String(run.phase!=='running'||paused))
      node.dataset.intent=isResult?(i===gate.correct?'right':i===run.lane&&run.picked?'wrong':''):''
    })
    if (announce && !ended && !ready) live.textContent=isResult?status.textContent:[gate.word.word,...gate.choices.map((c,i)=>(i+1)+': '+c.meaning)].join('. ')
    if(ended&&announce)summary()
  }
  function paint(){
    const p=run.phase==='ready'?.30:1-Math.max(0,run.remaining)/run.duration
    const z=gateDepth(p,reduced.matches)
    const show=run.phase!=='ready'
    scene.draw(run.distance,z,displayedLane,show,run.picked,reduced.matches)
    const {w,h}=scene.dimension()
    signs.forEach((gate,i)=>{
      gate.hidden=!show
      gate.dataset.selected=String(i===run.lane&&run.picked)
      const at=scene.view(i,z)
      gate.style.left=Math.max(16,Math.min(w-16,at.x))+'px'
      gate.style.top=at.y-h*(.06+.158*z)+4+'px'
      gate.style.transform='translate(-50%,-50%) scale('+(.76+.24*z)+')'
    })
    fill.style.transform='scaleX('+Math.max(0,1-p)+')'
    sign.dataset.urgent=String(run.remaining<1000)
    const time=(Math.ceil(run.remaining/100)/10).toFixed(1)+'s'
    if(clock.textContent!==time)clock.textContent=time
    root.dataset.phase=run.phase;root.dataset.paused=String(paused)
    root.dataset.lane=String(run.lane+1);root.dataset.limit=String(run.duration)
    root.dataset.depth=z.toFixed(4)
    root.dataset.remaining=String(Math.ceil(run.remaining))
  }
  function cancelFrame(){
    if(raf)clockHost.cancelAnimationFrame(raf)
    raf=0;last=0
  }
  function tick(now:number){
    if(!last)last=now
    const elapsed=now-last;last=now
    if(advance(run,elapsed)){
      if(run.phase==='feedback')audio.play(run.verdict==='right'?'correct':'wrong')
      else if(run.phase==='finish')audio.play(run.lives?'finish':'wrong')
      paintUI(true)
    }
    const ease=reduced.matches?1:1-Math.exp(-elapsed/52)
    displayedLane+=(run.lane-displayedLane)*ease
    if(Math.abs(run.lane-displayedLane)<.001)displayedLane=run.lane
    paint()
  }
  function loop(now:number){
    raf=0
    if(signal.aborted||paused||run.phase==='finish'||run.phase==='ready')return
    if(doc.hidden||!active()){pause();return}
    tick(now)
    if((run.phase as Phase)!=='finish')raf=clockHost.requestAnimationFrame(loop)
  }
  function setup(){
    if(!active()||doc.hidden)return
    cancelFrame();paused=false;sessionReview=[];displayedLane=1
    currentDeck=deck;run=makeRun(deck,'sprint') as Run
    launchMessage.hidden=true;paintUI();paint()
    first.focus({preventScroll:true})
  }
  function start(mode:Mode,words:Item[]=[],replayCurrent=false){
    if(!active()||doc.hidden)return
    if(!replayCurrent){
      const source=readSource()
      const next=source?sprintSourceDeck(source.words):deck
      if(!available()||next.length<3){
        launchMessage.textContent=l.sourceUnavailable;launchMessage.hidden=false
        return
      }
      currentDeck=next
    }
    launchMessage.hidden=true;audio.unlock()
    run=makeRun(currentDeck,mode,words) as Run
    run.phase='running'
    cancelFrame();paused=false;sessionReview=words;displayedLane=1
    paintUI(true);scene.resize();paint();last=clockHost.performance.now()
    toggle.focus({preventScroll:true})
    raf=clockHost.requestAnimationFrame(loop)
  }
  function pause(){
    if(paused||run.phase==='ready'||run.phase==='finish')return
    if(active()&&!doc.hidden)tick(clockHost.performance.now())
    if((run.phase as Phase)==='finish')return
    paused=true;pointer=undefined;cancelFrame();paintUI();paint()
    live.textContent=l.paused
    if(active()&&!doc.hidden)resumeButton.focus({preventScroll:true})
  }
  function pauseOrResume(){
    if(paused){
      if(doc.hidden||!active())return
      paused=false;paintUI(true);paint();toggle.focus({preventScroll:true})
      last=clockHost.performance.now();raf=clockHost.requestAnimationFrame(loop)
    }else pause()
  }
  function select(lane:number){
    if(paused||!active()||run.phase!=='running'||doc.hidden)return
    tick(clockHost.performance.now())
    const changed=!run.picked||lane!==run.lane
    if(choose(run,lane)){
      if(changed)audio.play('move')
      if(reduced.matches)displayedLane=run.lane
      paintUI();paint()
    }
  }
  doc.addEventListener('visibilitychange',()=>{if(doc.hidden)pause()},{signal})
  doc.addEventListener('keydown',event=>{
    if(event.defaultPrevented||event.isComposing||event.metaKey||event.ctrlKey||event.altKey||
        !active()||run.phase==='ready'||run.phase==='finish')return
    const key=event.key.toLowerCase()
    if(key==='p'&&!event.repeat){event.preventDefault();pauseOrResume();return}
    if(paused)return
    if(key==='arrowleft'||key==='arrowright'||key==='a'||key==='d'||/^[1-3]$/.test(key)){
      event.preventDefault();if(event.repeat)return
      const n=/^[1-3]$/.test(key)?Number(key)-1:Math.max(0,Math.min(2,run.lane+(['a','arrowleft'].includes(key)?-1:1)))
      select(n)
    }
  },{signal})
  board.addEventListener('pointerdown',event=>{
    if(event.isPrimary&&event.button===0&&!paused&&run.phase==='running'){
      pointer={id:event.pointerId,x:event.clientX,y:event.clientY}
      board.setPointerCapture(event.pointerId)
    }
  },{signal})
  board.addEventListener('pointerup',event=>{
    if(!pointer||event.pointerId!==pointer.id)return
    const x=event.clientX-pointer.x,y=event.clientY-pointer.y
    pointer=undefined
    if(Math.abs(y)>24&&Math.abs(y)>Math.abs(x))return
    if(Math.abs(x)>22)select(Math.max(0,Math.min(2,run.lane+Math.sign(x))))
    else {
      const b=board.getBoundingClientRect()
      select(Math.max(0,Math.min(2,Math.floor((event.clientX-b.left)/b.width*3))))
    }
  },{signal})
  board.addEventListener('pointercancel',()=>{pointer=undefined},{signal})
  signal.addEventListener('abort',()=>{cancelFrame();audio.close();obs.disconnect();root.remove();style.remove();original.hidden=false},{once:true})
  paintUI();scene.resize();paint()
  return true
}
