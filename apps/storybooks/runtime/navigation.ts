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
  // Imported copies retain their original HTML. Drop only the retired footer action.
  doc.querySelectorAll('footer.bar button[data-tb="books"]').forEach(button=>button.remove())
  // Keep the page counter and turn buttons anchored even on the first and last pages.
  const layout=doc.createElement('style')
  layout.textContent=`
    nav.controls:not([hidden]){display:grid;grid-template-columns:1fr auto 1fr;align-items:center}
    nav.controls>[data-action="prev"]{grid-area:1/1;justify-self:end}
    nav.controls>span{grid-area:1/2}
    nav.controls>:is([data-action="next"],[data-action="again"]){grid-area:1/3;justify-self:start}
  `
  doc.head.append(layout)
  signal.addEventListener('abort',()=>layout.remove(),{once:true})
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
  let paper:AudioBuffer|undefined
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
    const narrow=doc.defaultView?.matchMedia('(max-width:700px)').matches
    const side=forward?'right':'left'
    const spine=forward?'left':'right'
    const height=spread.clientHeight
    // Keep only the visible halves. Never copy inactive editors or other pages.
    function face(source:Element, edge:string) {
      const panel=doc.createElement('div')
      panel.style.cssText='position:absolute;inset-block:0;display:grid;background:var(--paper);overflow:hidden;backface-visibility:hidden'
      panel.style.width=narrow?'100%':'50%'
      panel.style.setProperty(edge,'0')
      const selectors=narrow?['.plate','.sheet[data-show="mode=read"]']:[edge==='left'?'.plate':'.sheet[data-show="mode=read"]']
      for(const selector of selectors){
        const part=source.querySelector(selector)!.cloneNode(true) as HTMLElement
        part.querySelectorAll('[hidden]').forEach(node=>node.remove())
        panel.append(part)
      }
      return panel
    }
    const page=controls.querySelector('[data-bind="page"]')?.textContent
    const front=reduced?null:face(spread,side)
    const base=reduced || narrow?null:face(spread,spine)
    return ()=>{
      if(signal.aborted || page===controls.querySelector('[data-bind="page"]')?.textContent)return
      if(audio && audio.state==='running'){
        rustle?.stop()
        rustle=audio.createBufferSource()
        rustle.buffer=paper ??= paperRustle()
        rustle.connect(audio.destination)
        rustle.start()
      }
      if(!front)return
      const stage=layer=doc.createElement('div')
      stage.inert=true
      stage.setAttribute('aria-hidden','true')
      stage.style.cssText='position:absolute;inset:0;pointer-events:none;z-index:8;perspective:3600px'
      if(base)stage.append(base)
      const duration=narrow?410:680
      const opts={duration,fill:'both' as const,easing:'cubic-bezier(.25,.18,.55,1)'}
      const shadow=doc.createElement('div')
      shadow.style.cssText='position:absolute;inset:0;background:linear-gradient(to right,transparent 6%,#39241648 50%,transparent 94%)'
      stage.append(shadow)
      const leaf=doc.createElement('div')
      leaf.style.cssText='position:absolute;inset-block:0;transform-style:preserve-3d;will-change:transform'
      leaf.style.width=narrow?'100%':'50%'
      leaf.style.setProperty(side,'0')
      leaf.style.transformOrigin=spine+' center'
      const back=narrow?null:face(spread,spine)
      const shades:HTMLElement[]=[]
      for(const panel of [front,back]){
        if(!panel)continue
        panel.style.width='100%'
        panel.style.transform=panel===front?'translateZ(.35px)':'rotateY(180deg) translateZ(.35px)'
        const shade=doc.createElement('div')
        shade.style.cssText='position:absolute;inset:0;background:linear-gradient(to '+(panel===front?side:spine)+',#38230c55,transparent 42%,#fff6d945 72%,#64452124)'
        panel.append(shade)
        shades.push(shade)
        leaf.append(panel)
      }
      stage.append(leaf)
      spread.append(stage)
      const direction=forward?-1:1
      // One shared transform keeps recto and verso attached to the spine.
      // The small shear lifts the outer corner without displacing the binding.
      const animation=leaf.animate([0,.25,.5,.75,1].map(t=>({
        transform:'rotateY('+direction*(narrow?94:180)*t+'deg) skewY('+
          direction*1.7*Math.sin(t*Math.PI)+'deg)'
      })),opts)
      for(const surface of [shadow,...shades])
        surface.animate([{opacity:0},{opacity:1},{opacity:0}],opts)
      const newHeight=spread.clientHeight
      if(newHeight!==height){
        // Ease the controls into place when the new text wraps to more lines.
        spread.animate([{height:height+'px'},{height:newHeight+'px'}],{duration,easing:'ease-in-out'})
      }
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
