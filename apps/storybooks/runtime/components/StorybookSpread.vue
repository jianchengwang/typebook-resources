<template>
  <article class="spread" :class="{ portrait, illustrated: !!page.image || !!scene }">
    <div v-if="page.image || scene" class="art-leaf">
      <div class="frame"><LighthouseArt v-if="scene" :page="scene" class="sample" /><img v-else :src="page.image" :alt="t('Illustration for page {number}', { number })" /></div>
      <footer><span>{{ t('Page {number}', { number }) }}</span><span>{{ counter }}</span></footer>
    </div>
    <div class="text-leaf">
      <header>
        <h2>{{ title || t('Untitled story') }}</h2>
        <StoryLanguageChoice v-model="mode" :label="t('Reading display')" />
      </header>
      <div class="paragraphs">
        <div v-for="(paragraph, index) in paragraphs" :key="index" class="pair">
          <p lang="en"><span v-for="(part, partIndex) in paragraph" :key="partIndex"
            :class="{ 'current-sentence yuki-speaking-sentence': part.index === currentPart, 'is-paused': paused && part.index === currentPart }"
            :aria-current="part.index === currentPart ? 'true' : undefined">{{ part.text }}</span></p>
          <p v-if="mode === 'bilingual' && aligned" class="translation" lang="zh-CN">{{ translations[index] }}</p>
        </div>
        <p v-if="!paragraphs.length">{{ t('This page has no text yet.') }}</p>
        <p v-if="mode === 'bilingual' && translations.length && !aligned" class="translation" lang="zh-CN">{{ page.translationZh }}</p>
        <p v-if="mode === 'bilingual' && paragraphs.length && !translations.length" class="missing">
          {{ t(page.translationNeedsReview ? 'English changed. Review the Chinese translation.' : 'Chinese translation pending.') }} <button @click="$emit('edit')">{{ t('Edit & generate') }}</button>
        </p>
      </div>
      <footer><span>{{ t(mode === 'bilingual' ? 'English with Chinese translation' : 'English only') }}</span><span>{{ counter }}</span></footer>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from '@/i18n'
import type { StoryLanguageMode, StoryPage } from '../utils/storybook'
import { publishedTranslation, translationParagraphs } from '../utils/storyTranslation'
import LighthouseArt from './LighthouseArt.vue'
import { samplePage } from '../utils/sampleArt'
import StoryLanguageChoice from './StoryLanguageChoice.vue'

const props = defineProps<{ page: StoryPage; title: string; number: number; total: number; portrait: boolean;
  parts: { text: string }[]; currentPart: number; paused: boolean }>()
const mode = defineModel<StoryLanguageMode>()
defineEmits<{ edit: [] }>()
const { t } = useI18n()
const scene = computed(()=>props.page.image ? 0 : samplePage(props.page.text))
const counter = computed(() => `${String(props.number).padStart(2, '0')} / ${String(props.total).padStart(2, '0')}`)
const paragraphs = computed(() => {
  const groups: { index: number; text: string }[][] = [[]]
  props.parts.forEach((part, index) => {
    part.text.split(/\r?\n/).forEach((text, line) => {
      if (line) groups.push([])
      if (text) groups[groups.length - 1].push({ index, text })
    })
  })
  return groups.filter(group => group.some(part => part.text.trim()))
})
const translations = computed(() => translationParagraphs(publishedTranslation(props.page)))
const aligned = computed(() => translations.value.length === paragraphs.value.length)
</script>

<style scoped>
.spread { margin-inline: auto; display: grid; width: 100%; max-width: 44rem; min-height: 28rem; background: var(--tb-panel); color: var(--tb-text); border: 1px solid var(--tb-border); border-radius: calc(var(--tb-radius) + 4px); overflow: hidden; box-shadow: var(--tb-shadow-float); }
.spread.illustrated { max-width: 65rem; grid-template-columns: minmax(0,1.08fr) minmax(0,1fr); min-height: 33.75rem; }
.art-leaf { background: var(--tb-card); padding: 1.5rem; display: flex; flex-direction: column; border-right: 1px solid var(--tb-border); }
.frame { background: var(--tb-bg); position: relative; flex: 1; border-radius: var(--tb-radius); overflow: hidden; min-height: 22.5rem; max-height: 36rem; }
.frame img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.art-leaf footer { margin-top: .875rem; }
.text-leaf { display: flex; flex-direction: column; gap: 1.75rem; padding: 2.5rem 2.75rem 2.25rem; }
.illustrated .text-leaf { background: linear-gradient(90deg, var(--tb-border), transparent 12px); }
header, footer { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .5rem; }
header { border-bottom: 1px solid var(--tb-border); padding-bottom: .875rem; }
h2 { font-size: .8125rem; font-weight: 700; overflow-wrap: anywhere; }
footer { font-size: .75rem; color: var(--tb-muted); }
.text-leaf footer { border-top: 1px solid var(--tb-border); padding-top: .875rem; }
footer span:last-child { font-variant-numeric: tabular-nums; }
.paragraphs { font-family: var(--tb-font-reading); flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 1.625rem; max-width: 44ch; }
.pair { display: grid; gap: .5rem; }
p { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
p[lang=en] { font-size: 1.25rem; line-height: 1.55; letter-spacing: -.015em; }
.translation, .missing { padding-left: .75rem; border-left: 2px solid var(--tb-border-strong); font-size: .875rem; line-height: 1.75; color: var(--tb-muted); }
.missing { border-left-style: dashed; }
.missing button { color: var(--tb-accent); text-decoration: underline; }
.portrait.illustrated { grid-template-columns: 1fr; max-width: 36rem; }
.portrait .frame { aspect-ratio: 4 / 5; flex: auto; min-height: 0; }
@container storybook (max-width: 860px) {
  .spread.illustrated { grid-template-columns: 1fr; min-height: auto; }
  .art-leaf { padding: 1rem; border-right: 0; }
  .frame { aspect-ratio: 16 / 10; min-height: 0; flex: auto; }
  .text-leaf { padding: 1.5rem; }
  .illustrated .text-leaf { background: none; }
  .paragraphs { max-width: 60ch; }
}
.frame .sample {position:absolute; inset:0}
.spread {border-radius:7px 18px 18px 7px;box-shadow:0 3px var(--tb-panel),0 4px var(--tb-border),0 7px #245245,0 16px 26px #493b2221}
.art-leaf {padding:1rem;background:var(--tb-panel)}
.paragraphs {font-family:Georgia,"Songti SC",serif}
p[lang=en] {font-size:clamp(1.25rem,2.1vw,1.7rem);line-height:1.52}
@container storybook (max-width:860px) {
 .frame:has(.sample) {aspect-ratio:12/11}
 .art-leaf footer {display:none}
 .text-leaf {padding-top:1rem;gap:1.125rem}
}
</style>
