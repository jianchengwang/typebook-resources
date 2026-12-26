import {getReadingAudioContext} from '@/platform/appVoices'
import type {PageState} from '@/utils/pageProgress'
// @ts-expect-error Shared, dependency-free JavaScript rules also run in the portable QuickJS fallback.
import {orbitStep} from './rules.mjs'
import css from './style.css?inline'

type Word={group:string;word:string;clue:string;example:string}
type Tile={letter:string;show:boolean;hint:boolean}
type OrbitState=PageState & {index:number;angle:number;pos:number;done:boolean;tiles:Tile[];feedback:string;autoNext?:boolean;soundOn?:boolean;chain?:number;pinned:number[];lastSolved?:number}
type Host={read:()=>PageState|undefined;commit:(next:PageState)=>boolean;active:()=>boolean}
const tau=2*Math.PI
const literal={
  en:['Auto next','Sound effects','Drag the rail or use ← →','Streak','Save last word','Last saved','Next word shortly','Current word complete'],
  'zh-CN':['自动换词','游戏音效','拖动轨道，或用 ← → 转向','连对','收藏上一词','上一词已收藏','即将换词','单词拼对啦'],
  ja:['自動で次へ','効果音','レールをドラッグ、または ← →','連続正解','前の単語を保存','前の単語を保存済み','まもなく次の単語','単語が完成']
}
const delay=880

// A quiet percussive click/tick. No sample download, sustained note, rhythm
// track or audio start without an explicit game gesture.
function effects(signal:AbortSignal) {
  const playing=new Set<AudioBufferSourceNode>()
  const buffers=new Map<string,AudioBuffer>()
  const stop=()=>{for(const node of playing)try{node.stop()}catch{};playing.clear()}
  signal.addEventListener('abort',stop,{once:true})
  return {stop, play(kind:'pick'|'miss'|'done',allow:()=>boolean){
    const audio=getReadingAudioContext()
    if(!audio)return
    const emit=()=>{
      if(signal.aborted||!allow()||audio.state!=='running')return
      let buffer=buffers.get(kind)
      if(!buffer){
        const seconds=kind==='done'?.18:kind==='miss'?.075:.09
        buffer=audio.createBuffer(1,Math.ceil(seconds*audio.sampleRate),audio.sampleRate)
        const values=buffer.getChannelData(0)
        let prev=0
        for(let i=0;i<values.length;i++){
          const t=i/audio.sampleRate
          const tick=(Math.random()*2-1), filtered=(tick-prev)
          prev=tick
          const fall=Math.exp(-t*(kind==='done'?31:62))
          values[i]=Math.min(t*520,1)*fall*(.033*filtered+.047*Math.sin(tau*(kind==='miss'?128:330)*t*Math.exp(-1.7*t)))
        }
        buffers.set(kind,buffer)
      }
      const node=audio.createBufferSource();node.buffer=buffer;node.connect(audio.destination)
      playing.add(node);node.onended=()=>{playing.delete(node);node.disconnect()};node.start()
    }
    if(audio.state==='running')emit()
    else void audio.resume().then(emit).catch(()=>{})
  }}
}

// This binder is reachable only after immutable source and bundle hashes
// match. Never load or evaluate a user's script in this runtime.
export function bindOrbit(doc:Document, deck:Word[], locale:keyof typeof literal, host:Host, signal:AbortSignal) {
  const root=doc.querySelector<HTMLElement>('main[data-tb="app"]')
  if(!root||signal.aborted)return
  const board=root.querySelector<HTMLElement>('.board'), world=root.querySelector<HTMLElement>('.world')
  const controls=root.querySelector<HTMLElement>('.yaw-controls'), feedback=root.querySelector<HTMLElement>('.feedback')
  const tiles=[...root.querySelectorAll<HTMLElement>('.tile')]
  const buttons=tiles.map(t=>t.querySelector<HTMLButtonElement>('button')!)
  const cells=[...root.querySelectorAll<HTMLElement>('.cell')]
  if(!board||!world||!controls||!feedback||buttons.length!==7||cells.length!==7||buttons.some(x=>!x))return
  const titles=literal[locale]||literal.en
  const style=doc.createElement('style');style.textContent=css;doc.head.append(style)
  root.classList.add('orbit-live')
  const el=<K extends keyof HTMLElementTagNameMap>(tag:K,c?:string)=>{const node=doc.createElement(tag);if(c)node.className=c;return node}
  const status=el('div','orbit-status')
  const autoLabel=el('label'), auto=el('input');auto.type='checkbox';autoLabel.append(auto,titles[0])
  const audioLabel=el('label'), audio=el('input');audio.type='checkbox';audioLabel.append(audio,titles[1])
  const chain=el('span','orbit-chain')
  const recent=el('button','orbit-recent');recent.type='button'
  status.append(autoLabel,audioLabel,chain,recent)
  feedback.before(status)
  const rail=el('button','orbit-drag');rail.type='button';rail.textContent=titles[2];rail.setAttribute('aria-label',titles[2])
  const oldControl=controls.querySelector('small')
  if(oldControl)oldControl.hidden=true
  controls.insertBefore(rail,controls.lastChild)
  const ring=el('div','orbit-track');ring.setAttribute('aria-hidden','true');board.prepend(ring)
  ring.append(el('i'),el('b'),el('em'))
  const advance=el('p','orbit-advance');advance.setAttribute('aria-hidden','true')
  feedback.append(advance)
  const announce=el('span','orbit-sr');announce.setAttribute('aria-live','polite');root.append(announce)
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)')
  const fx=effects(signal)
  let timeout:ReturnType<typeof setTimeout>|undefined
  let raf=0, phase=-.68, width=0, height=0, suppress=false, animating=false
  let drag:{id:number;x:number;phase:number;move:boolean}|undefined
  let last=host.read() as OrbitState|undefined
  const motion=new Set<Animation>()
  const abortMotion=()=>{for(const animation of motion)animation.cancel();motion.clear()}
  const cancel=()=>{if(timeout!==undefined)clearTimeout(timeout);timeout=undefined;advance.hidden=true}
  const stopRotate=()=>{cancelAnimationFrame(raf);raf=0;animating=false}
  function coords(state:OrbitState,x:number){
    const theta=phase+x*tau/Math.max(1,state.tiles.length)
    const z=Math.sin(theta), screenWidth=width<385?.319:.37
    return {x:Math.cos(theta)*width*screenWidth*(1+.075*z),y:z*height*.224+Math.cos(theta)*height*.06-height*.121,
      scale:1.04+.095*z, z}
  }
  function draw(){
    if(!last||!width||!height)return
    const points=last.tiles.map((_,i)=>coords(last!,i))
    const hit=width<420?53:67
    for(let pass=0;pass<3;pass++)for(let i=0;i<points.length;i++)for(let j=0;j<i;j++){
      const a=points[i],b=points[j],dx=a.x-b.x,dy=a.y-b.y
      const length=Math.hypot(dx,dy)
      if(length>=hit||length<.001)continue
      const push=(hit-length)/(2*length)
      a.x+=dx*push;a.y+=dy*push;b.x-=dx*push;b.y-=dy*push
    }
    tiles.forEach((t,i)=>{
      const p=points[i]
      if(!p)return
      t.style.transform='translate3d('+p.x+'px,'+p.y+'px,0) translate(-50%,-50%) scale('+p.scale+')'
      t.style.zIndex=String(2+Math.floor((1+p.z)*12))
    })
    ring.style.setProperty('--phase', phase+'rad')
  }
  function resize(){
    width=board!.clientWidth;height=board!.clientHeight
    draw()
  }
  const ro=new ResizeObserver(resize);ro.observe(board)
  function sync(){
    const state=host.read() as OrbitState|undefined
    if(state===last&&root?.classList.contains('orbit-ready'))return
    last=state
    root?.classList.add('orbit-ready')
    if(!last)return
    // Render letters in lowercase without changing the reducer, legacy deck, or stored game.
    for(const node of root!.querySelectorAll<HTMLElement>('.orb[data-bind], .cell b[data-bind]')){
      const value=node.textContent||''
      if(/^[A-Z]$/.test(value))node.textContent=value.toLowerCase()
    }
    auto.checked=last.autoNext!==false;audio.checked=last.soundOn!==false
    chain.textContent=titles[3]+' '+(last.chain||0)
    const word=last.lastSolved===undefined || last.lastSolved===last.index ? undefined:deck[last.lastSolved]
    recent.hidden=!word
    if(word){
      const pinned=last.pinned.includes(last.lastSolved!)
      recent.textContent=(pinned?'★ '+titles[5]:'☆ '+titles[4])+' · '+word.word.toLowerCase()
      recent.setAttribute('aria-pressed',String(pinned))
    }
    draw()
  }
  function spin(by:number){
    if(!host.active())return
    stopRotate()
    if(reduced.matches){ phase+=by;draw();return }
    const from=phase, start=performance.now();animating=true
    const step=(now:number)=>{
      if(signal.aborted||!host.active()){stopRotate();return}
      const p=Math.min(1,(now-start)/235)
      phase=from+by*(1-Math.pow(1-p,3));draw()
      if(p<1)raf=requestAnimationFrame(step)
      else {raf=0;animating=false}
    }
    raf=requestAnimationFrame(step)
  }
  function animated(node:Element,frames:Keyframe[],duration:number){
    if(reduced.matches)return
    const animation=node.animate(frames,{duration,easing:'cubic-bezier(.2,.72,.24,1)'})
    motion.add(animation)
    void animation.finished.catch(()=>{}).finally(()=>motion.delete(animation))
  }
  function trail(from:DOMRect, dest:DOMRect, label:string) {
    if(reduced.matches)return
    const burst=el('b','orbit-trail');burst.textContent=label.toLowerCase();burst.setAttribute('aria-hidden','true');burst.inert=true
    burst.style.left=from.x+from.width/2+'px';burst.style.top=from.y+from.height/2+'px';doc.body.append(burst)
    const dx=(dest.x+dest.width/2)-(from.x+from.width/2),dy=(dest.y+dest.height/2)-(from.y+from.height/2)
    const animation=burst.animate([{transform:'translate(-50%,-50%) scale(1)',opacity:.95},
      {transform:'translate('+dx*.49+'px,'+dy*.59+'px) scale(.83)',opacity:.9},
      {transform:'translate('+dx+'px,'+dy+'px) scale(.5)',opacity:0}],{duration:200,easing:'cubic-bezier(.13,.65,.32,1)'})
    motion.add(animation)
    void animation.finished.catch(()=>{}).finally(()=>{burst.remove();motion.delete(animation)})
  }
  function schedule(){
    cancel()
    if(!last?.done||!auto.checked||doc.visibilityState==='hidden')return
    const captured=last
    advance.hidden=false;advance.textContent=titles[6]
    timeout=setTimeout(()=>{
      timeout=undefined;advance.hidden=true
      if(!host.active()||signal.aborted||doc.visibilityState==='hidden'||host.read()!==captured||!captured.done)return
      run('next',false)
    },delay)
  }
  function focusNext(preferred:number,intoNext=false){
    const available=buttons.filter((_,j)=>last?.tiles[j]?.show)
    if(intoNext){available[0]?.focus({preventScroll:true});return}
    const next=buttons.find((_,j)=>j>preferred&&last?.tiles[j]?.show)||available[0]
    ;(next||root!.querySelector<HTMLButtonElement>('footer [data-action="next"]'))?.focus({preventScroll:true})
  }
  function run(action:string, gesture:boolean, keyboard=false){
    if(!host.active()||signal.aborted)return
    if(action==='turn-left'||action==='turn-right'){spin(action==='turn-left'?-.52:.52);return}
    const current=host.read() as OrbitState|undefined
    if(!current)return
    const pick=/^tile-[0-6]$/.test(action)?Number(action.slice(-1)):-1
    if(pick>=0 && (current.done||!current.tiles[pick]?.show))return
    const rect=pick>=0 && !reduced.matches?buttons[pick].getBoundingClientRect():undefined
    if(['redo','next','review','toggle-auto'].includes(action)||action.startsWith('set-'))cancel()
    if(['redo','next','review'].includes(action)||action.startsWith('set-'))abortMotion()
    let next: OrbitState
    try {next=orbitStep(current,deck,action)}catch{return}
    if(!host.commit(next))return
    sync()
    if(action==='toggle-sound'&&!audio.checked)fx.stop()
    if(action==='toggle-auto'&&auto.checked&&next.done)schedule()
    if(pick>=0){
      const correct=next.pos>current.pos, done=correct&&next.done
      if(gesture&&audio.checked)fx.play(done?'done':correct?'pick':'miss',()=>audio.checked&&host.active())
      if(correct){
        if(rect&&cells[current.pos])trail(rect,cells[current.pos].getBoundingClientRect(),current.tiles[pick].letter)
        if(done){animated(board!,[{filter:'brightness(1.12)'},{filter:'brightness(1)'}],365);announce.textContent=titles[7]+': '+next.word;schedule()}
        if(keyboard)focusNext(pick)
      }else{
        animated(buttons[pick],[{translate:'0'},{translate:'-4px'},{translate:'4px'},{translate:'0'}],180)
      }
    }else if(action==='next'||action==='redo'||action==='review'||action.startsWith('set-')){
      if(!next.done&& next.feedback!=='empty'){
        phase=-.68;draw()
        if(!reduced.matches)for(const [i,t] of tiles.entries())if(next.tiles[i]?.show)animated(t,[{opacity:.44},{opacity:1}],215)
        if(action==='next'&&!gesture&&root?.querySelector('footer [data-action="next"]:focus'))focusNext(-1,true)
      }
    }else if(timeout!==undefined&&next.done){
      // Star/save can change app state. Do not interrupt a user reading the
      // just-completed word by firing a stale timer.
      cancel()
    }
  }
  const actions=/^(?:tile-[0-6]|turn-(?:left|right)|star|hint|redo|next|review|set-(?:all|home|out|food|daily))$/
  root.addEventListener('click',event=>{
    if(!event.isTrusted)return
    const target=(event.target as Element)?.closest?.('button')
    if(!target||!root.contains(target))return
    if(suppress&&target.closest('.board')){suppress=false;event.preventDefault();event.stopPropagation();return}
    if(target.matches('[data-tb=speak],[data-tb=type]'))cancel()
    const action=target.getAttribute('data-action')||''
    if(!actions.test(action))return
    event.preventDefault();event.stopPropagation()
    run(action,true,event.detail===0)
  },{signal})
  for(const [input,action] of [[auto,'toggle-auto'],[audio,'toggle-sound']] as const){
    input.addEventListener('change',e=>{if(e.isTrusted)run(action,true)},{signal})
  }
  recent.addEventListener('click',e=>{if(e.isTrusted)run('star-last',true)},{signal})
  board.addEventListener('pointerdown',()=>{suppress=false;stopRotate()},{signal})
  board.addEventListener('focusin',()=>{if(animating)stopRotate()},{signal})
  rail.addEventListener('pointerdown',e=>{
    if(!e.isTrusted||!e.isPrimary||e.button!==0)return
    stopRotate();drag={id:e.pointerId,x:e.clientX,phase,move:false}
    try{rail.setPointerCapture(e.pointerId)}catch{}
  },{signal})
  rail.addEventListener('pointermove',e=>{
    if(!drag||drag.id!==e.pointerId)return
    const diff=e.clientX-drag.x
    if(!drag.move&&Math.abs(diff)<6)return
    drag.move=true
    phase=drag.phase+diff*.014;draw()
    rail.classList.add('dragging')
  },{signal})
  function settle(e:PointerEvent){
    if(!drag||e.pointerId!==drag.id)return
    suppress=drag.move;drag=undefined;rail.classList.remove('dragging')
  }
  rail.addEventListener('pointerup',settle,{signal});rail.addEventListener('pointercancel',settle,{signal});rail.addEventListener('lostpointercapture',settle,{signal})
  board.addEventListener('keydown',event=>{
    if(!event.isTrusted||event.altKey||event.ctrlKey||event.metaKey||event.isComposing)return
    if(event.key==='ArrowLeft'||event.key==='ArrowRight'){event.preventDefault();spin(event.key==='ArrowLeft'?-.52:.52)}
  },{signal})
  doc.addEventListener('visibilitychange',()=>{if(doc.visibilityState==='hidden'){cancel();stopRotate()}},{signal})
  signal.addEventListener('abort',()=>{
    cancel();stopRotate();abortMotion();ro.disconnect()
    for(const node of [status,rail,ring,style,advance,announce])node.remove()
    if(oldControl)oldControl.hidden=false
    for(const tile of tiles){tile.style.removeProperty('transform');tile.style.removeProperty('z-index')}
    root.classList.remove('orbit-live','orbit-ready')
  },{once:true})
  resize();sync()
  return {sync, cancel}
}
