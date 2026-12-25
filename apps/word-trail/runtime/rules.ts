import { pageModelData } from '../../utils/pageActivities.ts'
import { answerKey,shuffle,type GameWord } from '../../utils/wordGame.ts'

export type TrailStage='trail'|'guardian'
type Feedback={right:boolean;late:boolean;choice:number|null;answer:number;speed:number}
export type TrailBattle={
  stage:TrailStage; deck:GameWord[]; order:number[]; index:number; retries:number[]; missed:number[];
  hearts:number; shield:number; score:number; total:number; correct:number; combo:number; bestChain:number;
  feedback?:Feedback; done?:'victory'|'defeat'
}
export const HEALTH=4, SHIELDS=3

function meaningKey(value:string){return value.toLowerCase().normalize('NFKC').trim().replace(/[.!?。！？]$/,'')}
export function trailOptions(deck:readonly GameWord[],current:number,roll=Math.random) {
  const right=deck[current], used=new Set([meaningKey(right.clue)]), others=[]
  for(const row of shuffle(deck.map((_,i)=>i))){
    if(row===current)continue
    const key=meaningKey(deck[row].clue)
    if(!key||used.has(key))continue
    others.push(row);used.add(key)
    if(others.length===3)break
  }
  const correct=Math.floor(roll()*(others.length+1))
  others.splice(correct,0,current)
  return {ids:others,correct}
}
export function newTrailBattle(deck:GameWord[],targets=deck.map((_,i)=>i)):TrailBattle {
  return {stage:'trail',deck,order:shuffle([...new Set(targets)].filter(i=>Number.isInteger(i)&&!!deck[i])),index:0,
    retries:[],missed:[],hearts:HEALTH,shield:SHIELDS,score:0,total:0,correct:0,combo:0,bestChain:0}
}
export const target=(battle:TrailBattle)=>battle.order[battle.index]
export const seconds=(battle:TrailBattle,relaxed:boolean)=>
  relaxed ? 20000 : battle.stage==='guardian' ? 6900 : Math.max(5900,9300-battle.index*270)
export function strike(battle:TrailBattle, choice:number|null, answer:number, remaining:number, limit:number):TrailBattle {
  if(battle.feedback||battle.done||target(battle)===undefined)return battle
  const right=choice!==null&&choice===answer
  const speed=right ? Math.round(50*Math.max(0,Math.min(1,remaining/limit))) : 0
  const combo=right ? battle.combo+1 : 0
  const missed=right||battle.missed.includes(target(battle)) ? battle.missed : [...battle.missed,target(battle)]
  let order=battle.order, retries=battle.retries
  if(!right&&battle.stage==='trail'&&!retries.includes(target(battle))){
    order=battle.order.slice(); order.splice(Math.min(order.length,battle.index+3),0,target(battle))
    retries=[...retries,target(battle)]
  }
  return {...battle,order,retries,missed,hearts:battle.hearts-Number(!right),total:battle.total+1,correct:battle.correct+Number(right),
    bestChain:Math.max(battle.bestChain,combo),combo,score:battle.score+(right ? 100+speed+Math.min(8,combo-1)*10 : 0),
    shield:battle.shield-Number(right&&battle.stage==='guardian'),feedback:{right,late:choice===null,choice,answer,speed}}
}
export function advanceTrail(battle:TrailBattle):TrailBattle {
  if(!battle.feedback||battle.done)return battle
  const {feedback,...next}=battle
  if(!battle.hearts)return {...next,done:'defeat'}
  if(!battle.shield)return {...next,done:'victory'}
  if(battle.stage==='guardian')return {...next,index:(battle.index+1)%battle.order.length}
  if(battle.index+1<battle.order.length)return {...next,index:battle.index+1}
  const order=[...new Set([...next.missed,...shuffle(next.order)])].slice(0,SHIELDS)
  return {...next,stage:'guardian',index:0,order}
}

type Schedule={level:number;at:number}
type Review=Record<string,Schedule>
const day=24*60*60*1000
const spacing=[1,3,7,14,30]
const entryKey=(word:string)=>'w:'+answerKey(word)
function reviewRows(raw:unknown):[string,Schedule][] {
  if(!raw||typeof raw!=='object'||Array.isArray(raw))return []
  return Object.entries(raw).filter(([key,v])=>/^w:[a-z][a-z '-]{0,24}$/.test(key)&&
    v&&Number.isInteger(v.level)&&v.level>=0&&v.level<spacing.length&&Number.isSafeInteger(v.at)&&v.at>0).slice(0,128)
}
export function planReview(raw:unknown,deck:GameWord[],now=Date.now()){
  const data=new Map(reviewRows(raw))
  return deck.map((word,i)=>({i,at:data.get(entryKey(word.word))?.at})).filter(row=>(row.at??Infinity)<=now)
    .sort((a,b)=>a.at!-b.at!).map(row=>row.i)
}
export function planTrailReview(raw:unknown,word:string,right:boolean,now=Date.now()):Review{
  const key=entryKey(word), rows=reviewRows(raw), previous=rows.find(([k])=>k===key)?.[1]
  if(!/^w:[a-z][a-z '-]{0,24}$/.test(key))return Object.fromEntries(rows)
  // No practice streak inflation by repeating a word several times on the same day.
  const level = right && previous ? previous.at>now ? previous.level : Math.min(previous.level+1,spacing.length-1) : 0
  const at=right&&previous&&previous.at>now ? previous.at : now+spacing[level]*day
  return Object.fromEntries([[key,{level,at}],...rows.filter(([k])=>k!==key).slice(0,127)])
}

export function trailGeneratedDeck(raw:string,locale:string){
  if(raw.length>18000)return
  const data=pageModelData(raw)
  const title=typeof data?.title==='string' ? data.title.trim() : ''
  const clean=(text:unknown,limit:number)=>typeof text==='string'&&text.trim()&&text.trim().length<=limit&&
    !/[\x00-\x1f\x7f<>\u202a-\u202e\u2066-\u2069]/.test(text)
  if(!clean(title,64)||!Array.isArray(data?.words)||data.words.length<6||data.words.length>12)return
  const seen=new Set(), meanings=new Set()
  const words=[]
  for(const row of data.words){
    if(!row||typeof row.word!=='string'||typeof row.clue!=='string')return
    const name=row.word.trim().toLowerCase(), clue=row.clue.trim(), example=typeof row.example==='string'?row.example.trim():''
    if(!/^[a-z]+(?:[ '-][a-z]+)*$/.test(name)||name.length>24||seen.has(name)||!clean(clue,80)||meanings.has(meaningKey(clue))||
      example && (!clean(example,120)||!/^[\x20-\x7e’“”]+$/.test(example)) )return
    seen.add(name);meanings.add(meaningKey(clue))
    words.push({name,trans:[clue],...(locale==='ja'?{trans_ja:clue}:locale==='en'?{trans_en:clue}:{}),...(example?{example}:{})})
  }
  return {title,words}
}
