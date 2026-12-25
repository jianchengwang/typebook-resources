// Original one-shot foley. No recorded samples, network, music or per-frame Web Audio nodes.
export type ImpactKind='slash'|'hurt'|'shield'|'finish'
export const CONTACT_MS=68
export const impactKind=(right:boolean,boss:boolean,shieldsAfter:number):ImpactKind=>
  !right?'hurt':!boss?'slash':shieldsAfter===0?'finish':'shield'
const clamp=(v:number)=>Math.min(1,Math.max(0,v))
const smooth=(v:number)=>{const x=clamp(v);return x*x*(3-2*x)}
export function contactPose(ms:number,right:boolean){
  // Four poses: approach, contact, hold, recovery. Only visual time is held.
  const end=right?328:475
  const reach=smooth(ms/CONTACT_MS)*(1-smooth((ms-CONTACT_MS-38)/(end-CONTACT_MS-38)))
  const age=ms-CONTACT_MS
  const recoil=age<0?0:(1-Math.exp(-age/13))*Math.exp(-age/94)
  return {reach,recoil,age}
}
export function makeImpactWave(kind:ImpactKind,rate:number):Float32Array<ArrayBuffer>{
  const len=kind==='finish'?.33:kind==='shield'?.24:kind==='hurt'?.19:.16
  const samples=new Float32Array(Math.ceil((CONTACT_MS/1000+len)*rate))
  let seed=kind==='shield'?7491:kind==='hurt'?3819:kind==='finish'?5783:2109
  const white=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2147483648-1}
  const metal=kind==='shield'||kind==='finish',heavy=kind==='hurt'||kind==='finish'
  const lp=(hz:number)=>1-Math.exp(-2*Math.PI*hz/rate)
  const k1=lp(heavy?5200:6700),k2=lp(heavy?830:1650)
  let l1=0,l2=0,phase=0
  for(let i=0;i<samples.length;i++){
    const t=i/rate,age=t-CONTACT_MS/1000,n=white()
    l1+=k1*(n-l1);l2+=k2*(l1-l2)
    // A breath of air precedes contact, then a short midrange transient remains
    // audible even on phone speakers. Inharmonic resonances only for the shield.
    const air=clamp(t/.036)*clamp((.079-t)/.029)
    let s=(l1-l2)*air*(kind==='hurt'?.10:.24)
    if(age>=0){
      const e=Math.min(1,age/.0018)
      phase+=2*Math.PI*((heavy?70:105)+(heavy?225:310)*Math.exp(-age/.019))/rate
      s+=e*((Math.sin(phase)+.35*Math.sin(phase*2.23))*.32*Math.exp(-age/(heavy?.047:.027))+
        (l1-l2)*(.75*Math.exp(-age/.018)+.17*Math.exp(-age/.055)))
      if(metal){
        s+=e*.13*(Math.sin(age*10862)+.56*Math.sin(age*17934)+.29*Math.sin(age*22471))*Math.exp(-age/(kind==='finish'?.081:.046))
        for(const delay of kind==='finish'?[.032,.064,.101]:[.028,.053]){
          if(age>delay)s+=(l1-l2)*.28*Math.exp(-(age-delay)/.009)*Math.min(1,(age-delay)/.0015)
        }
      }
    }
    samples[i]=Math.tanh(s)*.54*clamp((samples.length-i-1)/(.008*rate))
  }
  return samples
}
export function createImpactAudio(){
  let ctx:AudioContext|undefined
  const cache=new Map<ImpactKind,AudioBuffer>(),sources=new Set<AudioBufferSourceNode>()
  function unlock(){
    try{
      if(!ctx&&window.AudioContext)ctx=new AudioContext({latencyHint:'interactive'})
      if(ctx&&ctx.state!=='running')void ctx.resume().catch(()=>{})
    }catch{ /* The game remains playable when the audio device is unavailable. */ }
  }
  function play(kind:ImpactKind){
    if(!ctx||ctx.state!=='running')return
    try{
      let buffer=cache.get(kind)
      if(!buffer){
        const wave=makeImpactWave(kind,24000)
        buffer=ctx.createBuffer(1,wave.length,24000);buffer.copyToChannel(wave,0);cache.set(kind,buffer)
      }
      const source=ctx.createBufferSource();source.buffer=buffer;source.connect(ctx.destination)
      sources.add(source);source.onended=()=>{sources.delete(source);source.disconnect()};source.start()
    }catch{/* Silent fallback must never interrupt an answer. */}
  }
  function stop(){ for(const source of sources){try{source.stop()}catch{/* ended */}} }
  function close(){stop();cache.clear();void ctx?.close().catch(()=>{});ctx=undefined}
  return {unlock,play,stop,close}
}
