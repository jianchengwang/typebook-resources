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
  listen.parentElement?.append(label)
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
      !spread || !spread.querySelector('.sheet[data-show="mode=read"]:not([hidden])') ||
      doc.defaultView?.matchMedia('(prefers-reduced-motion: reduce)').matches)return
    const forward=action==='next'
    const old=spread.cloneNode(true) as HTMLElement
    const height=spread.offsetHeight
    const page=controls.querySelector('[data-bind="page"]')?.textContent
    return ()=>{
      if(signal.aborted || page===controls.querySelector('[data-bind="page"]')?.textContent)return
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
      const front=leaf(old,side)
      const back=narrow?null:leaf(spread,side,true)
      spread.append(stage)
      const direction=forward?-1:1
      const options={duration:narrow?320:490,easing:'cubic-bezier(.35,.08,.23,1)',fill:'both' as const}
      function turn(face:HTMLElement,start:number,end:number) {
        face.style.transformOrigin=opposite+' center'
        return face.animate([0,.5,1].map(f=>({
          transform:'rotateY('+direction*(start+(end-start)*f)+'deg)',
          filter:'brightness('+(f===.5 ? .78 : 1)+')',
          boxShadow:f===.5?'0 8px 32px #43291355':'0 0 0 transparent'
        })),options)
      }
      const animation=turn(front,0,narrow?95:180)
      if(back)turn(back,-180,0)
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
