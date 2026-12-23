import { getReadingAudioContext } from '@/platform/appVoices'
import { paperRustle } from './utils/paper'

// Keep the live controls and media bindings in place. Only inert, temporary
// copies of the two leaves move, so navigation never writes an extra save.
export function readerNavigation(doc:Document, signal:AbortSignal) {
  const spread=doc.querySelector<HTMLElement>('article.spread')
  const controls=doc.querySelector('nav.controls')
  if(!spread?.querySelector('.plate') || !spread.querySelector('.sheet[data-show="mode=read"]') || !controls)return
  const listen=spread.querySelector<HTMLButtonElement>('.sheet[data-show="mode=read"] button[data-tb="speak"][data-from="line"]')
  if(!listen)return
  const label=doc.createElement('label')
  const auto=doc.createElement('input')
  auto.type='checkbox'
  auto.checked=true
  auto.style.cssText='accent-color:var(--green);width:16px;height:16px;margin:0'
  label.style.cssText='display:inline-flex;align-items:center;gap:6px;cursor:pointer;font-size:13px'
  const lang=doc.documentElement.lang
  label.append(auto,lang.startsWith('zh')?'自动翻页':lang.startsWith('ja')?'自動でめくる':'Auto-turn')
  const soundLabel=label.cloneNode(false) as HTMLLabelElement
  const sound=auto.cloneNode() as HTMLInputElement
  sound.checked=true
  soundLabel.append(sound,lang.startsWith('zh')?'翻页音效':lang.startsWith('ja')?'ページ音':'Page sound')
  listen.parentElement?.append(label,soundLabel)
  signal.addEventListener('abort',()=>soundLabel.remove(),{once:true})
  let rustle:AudioBufferSourceNode|undefined
  signal.addEventListener('abort',()=>rustle?.stop(),{once:true})
  signal.addEventListener('abort',()=>label.remove(),{once:true})
  let layer:HTMLElement|undefined
  const clear=()=>{layer?.remove();layer=undefined}
  signal.addEventListener('abort',clear,{once:true})
  function key(event:KeyboardEvent) {
    const action=event.key==='ArrowRight'?'next':event.key==='ArrowLeft'?'prev':''
    if(!action || !spread?.querySelector('.sheet[data-show="mode=read"]:not([hidden])'))return
    return controls?.querySelector<HTMLButtonElement>('button[data-tb="update"][data-action="'+action+'"]:not([hidden],[disabled])')
  }
  function before(button:Element) {
    clear()
    const action=button.getAttribute('data-action')
    if(!controls?.contains(button) || !['prev','next','again'].includes(action||'') ||
      !spread || !spread.querySelector('.sheet[data-show="mode=read"]:not([hidden])'))return
    const audio=sound.checked ? getReadingAudioContext() : null
    if(audio)void audio.resume().catch(()=>{})
    const reduced=doc.defaultView?.matchMedia('(prefers-reduced-motion: reduce)').matches
    const forward=action==='next'
    const old=spread.cloneNode(true) as HTMLElement
    const height=spread.offsetHeight
    const page=controls.querySelector('[data-bind="page"]')?.textContent
    return ()=>{
      if(signal.aborted || page===controls.querySelector('[data-bind="page"]')?.textContent)return
      if(audio && audio.state==='running'){
        rustle?.stop()
        rustle=audio.createBufferSource()
        rustle.buffer=paperRustle()
        rustle.connect(audio.destination)
        rustle.start()
      }
      if(reduced)return
      const stage=layer=doc.createElement('div')
      stage.inert=true
      stage.setAttribute('aria-hidden','true')
      stage.style.cssText='position:absolute;inset:0;pointer-events:none;z-index:8;perspective:1600px'
      const narrow=doc.defaultView?.matchMedia('(max-width:700px)').matches
      const side=forward?'right':'left'
      const opposite=forward?'left':'right'
      function leaf(source:HTMLElement,edge:string,back=false){
        const face=doc.createElement('div')
        face.style.cssText='position:absolute;inset-block:0;overflow:hidden;background:var(--paper);backface-visibility:hidden'
        face.style.width=narrow?'100%':'50%'
        face.style.setProperty(edge,'0')
        const copy=source.cloneNode(true) as HTMLElement
        copy.style.cssText='position:absolute;top:0;border:none;box-shadow:none;border-radius:0;pointer-events:none'
        copy.style.width=narrow?'100%':'200%'
        copy.style.height=source===old?height+'px':'100%'
        copy.style.setProperty(back?opposite:edge,'0')
        face.append(copy)
        stage.append(face)
        return face
      }
      if(!narrow)leaf(old,opposite)
      const shadow=doc.createElement('div')
      shadow.style.cssText='position:absolute;inset:0;background:linear-gradient(to right,transparent 12%,#331e0c55 50%,transparent 88%)'
      shadow.animate([{opacity:0},{opacity:1},{opacity:0}],{duration:625,fill:'both'})
      stage.append(shadow)
      // Integrate the varying angle across the sheet. The loose edge
      // leads the spine on lift and settles slightly later on landing.
      const direction=forward?1:-1
      const width=spread.clientWidth/(narrow?1:2)
      const count=8, strip=width/count
      const frames:Keyframe[][]=Array.from({length:count},()=>[])
      for(let k=0;k<=20;k++){
        const t=k/20, arc=Math.sin(Math.PI*t)
        let x=0,z=0
        for(let i=0;i<count;i++){
          const angle=(narrow?2.04:Math.PI)*(.5-.5*Math.cos(t*Math.PI))+
            ((i+.5)/count-.5)*arc*Math.cos(t*Math.PI)*1.25
          const dx=strip*Math.cos(angle), dz=strip*Math.sin(angle)
          frames[i].push({
            transform:'translate3d('+direction*(x+dx/2-strip/2)+'px,0,'+(z+dz/2)+'px) rotateY('+(-direction*angle)+'rad)'
          })
          x+=dx; z+=dz
        }
      }
      const opts={duration:625,fill:'both' as const}
      let animation:Animation|undefined
      for(let i=0;i<count;i++){
        const slice=doc.createElement('div')
        slice.style.cssText='position:absolute;inset-block:0;transform-style:preserve-3d'
        slice.style.width=strip+1+'px'
        slice.style.setProperty(opposite,narrow?'0':'50%')
        for(const back of narrow?[false]:[false,true]){
          const face=leaf(back?spread:old,side,back)
          face.style.width='100%'
          const copy=face.firstElementChild as HTMLElement
          copy.style.width=spread.clientWidth+'px'
          copy.style.setProperty(back?opposite:side,-(count-i-1)*strip+'px')
          if(back)face.style.transform='rotateY(180deg)'
          const shade=doc.createElement('div')
          const a=.24*(1-i/count), b=.24*(1-(i+1)/count)
          shade.style.cssText='position:absolute;inset:0;background:linear-gradient(to '+(back?opposite:side)+',rgba(41,25,9,'+a+'),rgba(41,25,9,'+b+'))'
          shade.animate([{opacity:0},{opacity:1},{opacity:0}],opts)
          face.append(shade)
          slice.append(face)
        }
        stage.append(slice)
        animation=slice.animate(frames[i],opts)
      }
      spread.append(stage)
      if(!animation)return
      const done=()=>{if(layer===stage)clear()}
      animation.onfinish=animation.oncancel=done
    }
  }
  function narration(target:EventTarget|null){
    if(!(target as Element)?.closest?.('button')?.isSameNode(listen!))return
    const page=()=>Number(controls?.querySelector('[data-bind="page"]')?.textContent)
    const total=Number(controls?.querySelector('[data-bind="total"]')?.textContent)
    let current=page()
    if(!current || !Number.isInteger(total) || total>8)return
    return {
      next(){
        if(!auto.checked || current!==page() || current>=total || !listen?.getClientRects().length)return
        return controls?.querySelector<HTMLButtonElement>('button[data-tb="update"][data-action="next"]:not([hidden],[disabled])')
      },
      text(){
        if(page()!==current+1 || !listen?.getClientRects().length)return
        current++
        return spread?.querySelector('.reading[data-bind="line"]')?.textContent?.trim()
      }
    }
  }
  return {key,before,narration}
}
