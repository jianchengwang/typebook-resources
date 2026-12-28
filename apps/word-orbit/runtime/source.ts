import type { ArcadeVocabularySource } from '@/utils/officialArcade'

export type OrbitWord={group:string;word:string;clue:string;example:string}
const unsafe=/[\p{Cc}\p{Cf}<>]/u

export function orbitSourceDeck(source:ArcadeVocabularySource): OrbitWord[] {
  const deck:OrbitWord[]=[], seen=new Set<string>()
  for(const item of source.words.slice(0,160)){
    const word=item.word.trim().toLowerCase(),clue=item.clue.trim()
    if(!/^[a-z]{3,7}$/.test(word)||!clue||clue.length>160||unsafe.test(clue)||seen.has(word))continue
    seen.add(word)
    // Preserve a supplied example, but never invent one for a dictionary card.
    const sample=item.example?.trim()
    const example=sample&&sample.length<=200&&!unsafe.test(sample)?sample:word
    deck.push({word,clue,example,group:'daily'})
    if(deck.length===80)break
  }
  return deck
}
