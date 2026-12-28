export const livesPerRun = 3
export const runLength = 12
export const pace = {
  sprint: {first:4000, decrement:275, floor:2120},
  steady: {first:5700, decrement:220, floor:3850}
}
const interval = (mode, i) => Math.max(pace[mode].floor, pace[mode].first - pace[mode].decrement*i)
function mix(array, random) {
  for (let i = array.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i+1))
    ;[array[i],array[j]] = [array[j],array[i]]
  }
  return array
}
export function validateDeck(deck) {
  return Array.isArray(deck) && deck.length === 24
    && new Set(deck.map(item => item?.word)).size === deck.length
    && new Set(deck.map(item => item?.meaning)).size === deck.length
    && deck.every(item => item && /^[a-z]{3,12}$/.test(item.word) && typeof item.meaning === 'string'
      && item.meaning.length >= 1 && item.meaning.length <= 46 && Number.isInteger(item.group) && item.group >= 0 && item.group <= 7
      && typeof item.example === 'string' && item.example.length >= 10 && item.example.length <= 130
      && deck.filter(w => w.group === item.group).length === 3)
}
/** Convert a selected local or generated vocabulary source, not the immutable package. */
export function sprintSourceDeck(words) {
  const deck=[], seen=new Set(), meanings=new Set()
  for(const item of words.slice(0,160)){
    const word=item.word.trim().toLowerCase(), clue=item.clue.trim()
    if(!/^[a-z]{3,12}$/.test(word)||!clue||/[\p{Cc}\p{Cf}<>]/u.test(clue)||seen.has(word))continue
    const meaning=clue.length<=46?clue:clue.slice(0,45).trimEnd()+'…'
    const identity=meaning.normalize('NFKC').toLowerCase().replace(/[\p{P}\p{Z}]/gu,'')
    if(!identity||meanings.has(identity))continue
    seen.add(word);meanings.add(identity)
    const sample=typeof item.example==='string'?item.example.trim():''
    const example=sample&&sample.length<=130&&!/[\p{Cc}\p{Cf}<>]/u.test(sample)?sample:''
    deck.push({word,meaning,example,group:Math.floor(deck.length/3)})
    if(deck.length===48)break
  }
  return deck.length>=3?deck:[]
}
export function makeRun(deck, mode, review = [], random = Math.random) {
  const words = review.length ? mix([...new Set(review)], random) : mix(deck.slice(), random).slice(0, runLength)
  const gates = words.map(word => {
    const group=deck.filter(item=>item.group===word.group)
    if(group.length<3){
      const others=mix(deck.filter(item=>item.group!==word.group),random)
      group.push(...others.slice(0,3-group.length))
    }
    const choices = mix(group, random)
    return {word, choices, correct:choices.indexOf(word)}
  })
  // Random every run, with no three consecutive gates in the same lane.
  for(let i=2;i<gates.length;i++){
    const g=gates[i]
    if(g.correct===gates[i-1].correct && g.correct===gates[i-2].correct) {
      const next=(g.correct + 1 + Math.floor(random()*2)) % 3
      ;[g.choices[g.correct],g.choices[next]]=[g.choices[next],g.choices[g.correct]]
      g.correct=next
    }
  }
  const run = {phase:'ready', mode, isReview:review.length>0, gates, index:0, lane:1, picked:false, chosenAt:0,
    remaining:interval(mode,0), duration:interval(mode,0), feedbackLeft:0, score:0, lives:livesPerRun,
    chain:0, bestChain:0, correct:0, wrong:[], verdict:'', distance:0}
  return run
}
export function choose(run, lane) {
  if (run.phase !== 'running' || !Number.isInteger(lane) || lane < 0 || lane > 2 || run.remaining <= 0) return false
  if(!run.picked || run.lane !== lane) run.chosenAt = run.remaining
  run.lane = lane
  run.picked = true
  return true
}
export function advance(run, elapsed) {
  if (!Number.isFinite(elapsed) || elapsed <= 0) return false
  if (run.phase === 'running') {
    run.distance += Math.min(elapsed,run.remaining)
    run.remaining = Math.max(0, run.remaining - elapsed)
    if (run.remaining > 0) return false
    const gate = run.gates[run.index]
    const right = run.picked && run.lane === gate.correct
    if (right) {
      run.chain++
      run.correct++
      run.bestChain = Math.max(run.chain,run.bestChain)
      run.score += 100 + Math.min(50,(run.chain-1)*10) + Math.round(25*run.chosenAt/run.duration)
      run.verdict = 'right'
    } else {
      run.verdict = run.picked ? 'wrong' : 'late'
      run.chain = 0
      run.lives--
      run.wrong.push({word:gate.word, choice:run.picked ? gate.choices[run.lane] : undefined})
    }
    run.phase = 'feedback'
    run.feedbackLeft = right ? 630 : 980
    return true
  }
  if (run.phase === 'feedback') {
    run.feedbackLeft -= elapsed
    if (run.feedbackLeft > 0) return false
    if (!run.lives || run.index === run.gates.length-1) {
      run.phase = 'finish'
      return true
    }
    run.index++
    run.remaining = run.duration = interval(run.mode,run.index)
    run.picked = false
    run.chosenAt = 0
    run.verdict = ''
    run.phase = 'running'
    return true
  }
  return false
}

// All gates use the same track coordinate as the robot. Zero is the
// skyline; there is no separate early collision radius or visual deadline.
export const horizon = .213
export const crossing = .842
export function gateDepth(progress, reducedMotion = false) {
  const p = Math.min(1, Math.max(0, progress))
  if (p === 1) return crossing
  if (reducedMotion) return .33
  return .022 + (crossing - .022) * p * (.69 + .31*p)
}
