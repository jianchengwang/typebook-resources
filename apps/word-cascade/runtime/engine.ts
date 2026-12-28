/** Four by four board. Coordinates are row-major; pieces have stable identities for falling animations. */
export const side=4
export type Entry={word:string,clue:string}
export type Piece={id:number,ch:string}
export type Rng=()=>number
const range=Array.from({length:16},(_,i)=>i)
const sample=<T>(a:T[],rng:Rng)=>a[Math.floor(rng()*a.length)%a.length]
export function adjacent(a:number,b:number){return a>=0 && a<16 && b>=0 && b<16 && a!==b && Math.abs((a>>2)-(b>>2))<=1 && Math.abs((a%4)-(b%4))<=1}
const neighbors=range.map(i=>range.filter(j=>adjacent(i,j)))
export function playable(rows:Entry[]){const seen=new Set<string>();return rows.flatMap(v=>{const word=v.word.trim().toLowerCase();if(!/^[a-z]{2,10}$/.test(word)||seen.has(word))return [];seen.add(word);return [{word,clue:v.clue}]})}
export function extend(path:number[],i:number){if(!range.includes(i))return path;if(!path.length)return [i];if(path.length>1&&path[path.length-2]===i)return path.slice(0,-1);return !path.includes(i)&&adjacent(path[path.length-1],i)?[...path,i]:path}
export function spell(board:Piece[],path:number[]){return path.map(i=>board[i]?.ch||'').join('')}
export function trace(board:Piece[],word:string){
  const path:number[]=[]
  function walk(i:number,p:number,mask:number):boolean{if(mask&(1<<i)||board[i]?.ch!==word[p])return false
    path.push(i);if(p===word.length-1||neighbors[i].some(j=>walk(j,p+1,mask|(1<<i))))return true;path.pop();return false}
  for(const i of range)if(walk(i,0,0))return path
  return []
}
export function solution(board:Piece[],deck:Entry[],avoid=''){for(const e of deck.filter(e=>e.word!==avoid).concat(deck.filter(e=>e.word===avoid))){const path=trace(board,e.word);if(path.length)return {entry:e,path}}}
export function recognize(word:string,deck:Entry[],isGeneral:(word:string)=>boolean){
  const entry=deck.find(e=>e.word===word)
  if(entry)return {entry,extra:false}
  if(/^[a-z]{3,10}$/.test(word)&&isGeneral(word))return {entry:{word,clue:''},extra:true}
}
export type Clue=NonNullable<ReturnType<typeof solution>>
export function nextHint(board:Piece[],deck:Entry[],avoid:string,current?:{clue:Clue;full:boolean}){
  if(current)return {clue:current.clue,full:true}
  const clue=solution(board,deck,avoid)
  if(clue)return {clue,full:false}
}
export function factory(rng:Rng=Math.random){
  let seq=0
  const piece=(ch:string):Piece=>({id:++seq,ch})
  const letters=(deck:Entry[])=>deck.flatMap(w=>[...w.word])
  function fresh(deck:Entry[],avoid=''){
    if(!deck.length)throw new Error('Empty word set')
    const pool=letters(deck), b=range.map(()=>piece(sample(pool,rng))), alternatives=deck.filter(e=>e.word!==avoid)
    const target=sample(alternatives.length?alternatives:deck,rng)
    // A randomly reflected / transposed winding path cannot trap a long word.
    const flipX=rng()<.5,flipY=rng()<.5,transpose=rng()<.5
    const snake=range.map(i=>{let y=i>>2,x=y%2?3-(i%4):i%4;if(flipX)x=3-x;if(flipY)y=3-y;return transpose?4*x+y:4*y+x})
    if(rng()<.5)snake.reverse()
    // Seed several distinct harvests, not a board that must be replaced after the first word.
    let free=16,offset=0,item:Entry|undefined=target
    const seen=new Set<string>()
    while(item){const w=item.word;seen.add(w);[...w].forEach((ch,i)=>{b[snake[offset+i]].ch=ch})
      offset+=w.length;free-=w.length
      const more=deck.filter(e=>!seen.has(e.word)&&e.word.length<=free)
      item=more.length?sample(more,rng):undefined
    }
    return b
  }
  function fall(board:Piece[],path:number[],deck:Entry[]){const next=board.slice(),gone=new Set(path),pool=letters(deck)
    for(let x=0;x<4;x++){const col=range.filter(i=>i%4===x),keep=col.filter(i=>!gone.has(i)).map(i=>board[i]),drop=4-keep.length
      col.forEach((i,y)=>{next[i]=y<drop?piece(sample(pool,rng)):keep[y-drop]})}
    return next
  }
  function refill(board:Piece[],path:number[],deck:Entry[]){const fallen=fall(board,path,deck),avoid=spell(board,path)
    if(solution(fallen,deck,avoid))return {board:fallen,reshuffled:false}
    // Shape only the newly falling letters into a viable path if chance left none.
    // Existing pieces retain letter, identity and position. A full redeal is the last resort.
    const old=new Set(board.map(t=>t.id)),route:number[]=[]
    const ordered=[...deck.filter(e=>e.word!==avoid),...deck.filter(e=>e.word===avoid)].sort((a,b)=>a.word.length-b.word.length)
    for(const {word} of ordered){
      let budget=3500
      function fit(i:number,p:number,mask:number):boolean{
        if(--budget<0||mask&(1<<i)||old.has(fallen[i].id)&&fallen[i].ch!==word[p])return false
        route.push(i)
        if(p===word.length-1||neighbors[i].some(j=>fit(j,p+1,mask|(1<<i))))return true
        route.pop();return false
      }
      if(range.some(i=>fit(i,0,0))){route.forEach((i,p)=>{if(!old.has(fallen[i].id))fallen[i].ch=word[p]});return {board:fallen,reshuffled:false}}
    }
    return {board:fresh(deck,avoid),reshuffled:true}}
  return {fresh,fall,refill}
}

/** Model results become ordinary local dictionaries only after preview. Keep
 * board-incompatible rows out of the saved dictionary as well as the board. */
export function cascadeGeneratedDeck(data:unknown,locale:string){
  if(!data||typeof data!=='object')return
  const {title,words:source}=data as {title?:unknown;words?:unknown}
  const plain=(value:unknown,limit:number)=>typeof value==='string'&&value.trim().length<=limit&&
    !/[\x00-\x1f\x7f<>\u202a-\u202e\u2066-\u2069]/.test(value.trim())?value.trim():''
  const name=plain(title,64)
  if(!name||!Array.isArray(source)||source.length<6||source.length>12)return
  const seen=new Set<string>()
  const words=source.flatMap(row=>{
    if(!row||typeof row!=='object'||typeof row.word!=='string')return []
    const word=row.word.trim().toLowerCase(),clue=plain(row.clue,80)
    if(!/^[a-z]{2,10}$/.test(word)||!clue||seen.has(word))return []
    seen.add(word)
    return [{name:word,trans:[clue],...(locale==='ja'?{trans_ja:clue}:locale==='en'?{trans_en:clue}:{})}]
  })
  if(words.length>=6)return {title:name,words}
}
