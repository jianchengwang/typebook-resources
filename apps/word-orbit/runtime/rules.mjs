// One transition implementation is compiled into the trusted interactive
// runtime and the portable app's isolated rule fallback.
export function orbitStep(previous, deck, a, random = Math.random){
const s = JSON.parse(JSON.stringify(previous))
if(!Array.isArray(deck)||!deck.length||deck.length>80||deck.some(w=>!w||typeof w.word!=="string"||!/^[a-z]{3,7}$/.test(w.word)||!["home","out","food","daily"].includes(w.group)||typeof w.clue!=="string"||!w.clue.trim()||w.clue.length>160||typeof w.example!=="string"||!w.example.trim()||w.example.length>200)||new Set(deck.map(w=>w.word)).size!==deck.length)throw Error()
if(!Number.isInteger(s.index)||!deck[s.index])s.index=0
s.pinned=Array.isArray(s.pinned)?[...new Set(s.pinned.filter(i=>Number.isInteger(i)&&deck[i]))]:[]
function start(index){
  s.index=index
  s.angle=2
  s.pos=0
  s.used=[]
  s.done=false
  s.hint=-1
  s.feedback="idle"
  const letters=deck[index].word.toUpperCase().split("")
  for(let i=letters.length-1;i>0;i--){
    const j=Math.floor(random()*(i+1))
    ;[letters[i],letters[j]]=[letters[j],letters[i]]
  }
  if(letters.join("")===deck[index].word.toUpperCase())letters.push(letters.shift())
  s.tiles=letters.map(letter=>({letter,show:true,hint:false}))
}
function eligible(){
  return deck.map((w,i)=>i).filter(i=>s.review?s.pinned.includes(i):s.group==="all"||deck[i].group===s.group)
}
if(!Number.isSafeInteger(s.score)||s.score<0)s.score=0
if(!Number.isSafeInteger(s.chain)||s.chain<0)s.chain=0
if(a==="toggle-auto"){
  s.autoNext=s.autoNext===false
}else if(a==="toggle-sound"){
  s.soundOn=s.soundOn===false
}else if(a==="star-last"){
  if(Number.isInteger(s.lastSolved)&&deck[s.lastSolved]){
    const found=s.pinned.indexOf(s.lastSolved)
    if(found<0)s.pinned.push(s.lastSolved)
    else s.pinned.splice(found,1)
  }
}else if(a.startsWith("set-")&&["all","home","out","food","daily"].includes(a.slice(4))){
  s.chain=0
  s.group=a.slice(4)
  s.review=false
  const first=eligible()[0]
  if(first!==undefined)start(first)
  else s.feedback="empty"
}else if(a==="review"){
  if(s.pinned.length){s.review=true;s.group="saved";s.chain=0;start(eligible()[0])}
  else s.feedback="empty"
}else if(a==="star"){
  const found=s.pinned.indexOf(s.index)
  if(found<0)s.pinned.push(s.index)
  else s.pinned.splice(found,1)
}else if(a==="next"){
  const list=eligible(), here=list.indexOf(s.index)
  if(list.length){if(!s.done)s.chain=0;start(list[(here+1)%list.length])}
  else s.feedback="empty"
}else if(a==="redo"){
  start(s.index)
}else if(a==="turn-left"||a==="turn-right"){
  const step=a==="turn-left"?-1:1
  s.angle=(s.angle+step+5)%5
}else if(a==="hint"&&!s.done){
  s.hint=s.tiles.findIndex((t,i)=>!s.used.includes(i)&&t.letter===deck[s.index].word[s.pos].toUpperCase())
  s.feedback="hint"
}else if(/^tile-[0-6]$/.test(a)&&!s.done){
  const i=Number(a.slice(-1)), t=s.tiles[i]
  if(t&&!s.used.includes(i)){
    s.hint=-1
    if(t.letter===deck[s.index].word[s.pos].toUpperCase()){
      s.used.push(i)
      s.pos++
      s.done=s.pos===deck[s.index].word.length
      if(s.done){ s.score++; s.chain=(Number.isSafeInteger(s.chain)?s.chain:0)+1; s.lastSolved=s.index }
      s.feedback=s.done?"done":"idle"
    }else {s.feedback="miss";s.chain=0}
  }
}
const w=deck[s.index]
s.word=w.word
s.example=w.example
s.clue=w.clue
s.prompt=String(w.word.length)
s.tiles=s.tiles.map((t,i)=>({letter:t.letter,show:!s.used.includes(i),hint:s.hint===i}))
s.cells=w.word.toUpperCase().split("").map((letter,i)=>({letter:i<s.pos?letter:"",show:true,next:i===s.pos}))
s.favorite=s.pinned.includes(s.index)
s.pinCount=s.pinned.length
s.preview=s.pinned.length?s.pinned.map(i=>deck[i].word+"  ·  "+deck[i].clue).join("\n"):"—"
return s
}
