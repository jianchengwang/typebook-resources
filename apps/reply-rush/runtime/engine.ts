export type Actor='aunt'|'boss'|'cousin'
export type Reply={label:string;text:string;gloss:string;reaction:string;note:string}
export type Scene={id:string;actor:Actor;name:string;place:string;prompt:string;gloss:string;options:Reply[]}
export type ReplyRushBank={replyRush:1;scenes:Scene[]}
const line=(s:unknown,max:number):s is string=>typeof s==='string'&&!!s.trim()&&s.length<=max
const record=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==='object'&&!Array.isArray(v)
export function readScenes(v:unknown):Scene[]{
  if(!record(v)||v.replyRush!==1||!Array.isArray(v.scenes)||v.scenes.length<3||v.scenes.length>60)return []
  const out:Scene[]=[]
  for(const x of v.scenes){
    if(!record(x)||!line(x.id,50)||out.some(s=>s.id===x.id)||!['aunt','boss','cousin'].includes(String(x.actor))||!line(x.name,70)||!line(x.place,100)||!line(x.prompt,220)||!line(x.gloss,220)||!Array.isArray(x.options)||x.options.length!==2)return []
    for(const y of x.options)if(!record(y)||!line(y.text,100)||!/^[a-zA-Z0-9.,!?' :;-]+$/.test(canonical(y.text))||!line(y.label,90)||!line(y.gloss,220)||!line(y.reaction,220)||!line(y.note,300))return []
    out.push(x as Scene)
  }
  return out
}
export const canonical=(value:string)=>value.replace(/[’‘]/g,"'").replace(/[–—]/g,'-').replace(/\u00a0/g,' ').toLowerCase()
/** Keep the matching prefix. Reject, but never silently skip, an incorrect inserted character. */
export function matchInput(target:string,previous:string,raw:string){
  const goal=canonical(target), input=canonical(raw)
  let i=0
  while(i<goal.length&&i<input.length&&goal[i]===input[i])i++
  const wrong=i<input.length
  return {value:target.slice(0,i),added:Math.max(0,i-previous.length),wrong,done:i===goal.length}
}
export function runScenes(bank:Scene[],run:number){if(!bank.length)return [];const offset=(Math.max(0,Math.floor(run))*3)%bank.length;return Array.from({length:Math.min(3,bank.length)},(_,i)=>bank[(i+offset)%bank.length])}
export const points=(mistakes:number,timed:boolean)=>Math.max(30,100-Math.min(14,Math.max(0,mistakes))*5)+(timed?25:0)
