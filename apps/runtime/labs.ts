import { parsePositionLab, defaultPositionLab, positionSentence } from './position-lab/lesson.ts'
import { parseTimeLab, defaultTimeLab, timeExample } from './time-lab/lesson.ts'
import { strings as position } from './position-lab/strings.ts'
import { strings as time } from './time-lab/strings.ts'

type Locale = 'en' | 'zh-CN' | 'ja'
export const labPath = (id: string) => '/companion/labs/' + id

// Build-reviewed packages supply their own small validator and renderer. This
// never reads installed ZIPs, model HTML, or remotely proposed module URLs.
function register<Id extends string, Input>(id: Id, definition: {
  local: Record<Locale, {app:string;launch:string}>
  rationale: string
  example: Input
  validate: (input: unknown) => Input | null
  summarize: (input: Input) => string
}) {
  const make = (input: Input) => ({ type: 'lab' as const, app: id, input })
  return {
    ...definition, id,
    parse(raw: unknown) {
      const value = definition.validate(raw)
      return value ? make(value) : null
    },
    sample: make(definition.example),
    // Summary text for copying only. Never inspect or carry an attempt.
    summary(raw: unknown) {
      const value = definition.validate(raw)
      return value ? definition.summarize(value) : ''
    },
  }
}

export const labRegistry = [
  register('position-lab', {
    local: position, example: defaultPositionLab, validate: parsePositionLab,
    summarize: input => positionSentence(input.scene, input.start),
    rationale: 'For concrete spatial in/on/under positions when moving an object teaches the distinction. Not for time or abstract usages. Input: scene is key-box, apple-basket or ball-crate; start is in, on or under.',
  }),
  register('time-lab', {
    local: time, example: defaultTimeLab, validate: parseTimeLab,
    summarize: input => timeExample(input.scene, input.start).sentence,
    rationale: 'For contrasting a finished past period with a situation that still reaches the present. Not for every use of the present perfect or a time phrase translation. Input: scene is home (living in London) or study (studying French); start is ended or ongoing.',
  }),
] as const

type LabEntry = typeof labRegistry[number]
export type LabLesson = NonNullable<ReturnType<LabEntry['parse']>>
export const labEntry = (id: unknown) => labRegistry.find(entry => entry.id === id)
export function parseLab(raw: unknown): LabLesson | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null
  const value = raw as Record<string, unknown>
  if (Object.keys(value).length !== 3 || !['type','app','input'].every(key => Object.hasOwn(value, key)) || value.type !== 'lab') return null
  return labEntry(value.app)?.parse(value.input) ?? null
}
export function labSummary(lesson: LabLesson) {
  return labEntry(lesson.app)?.summary(lesson.input) || ''
}
export const LAB_FORMATS = [
  'Only if a registered lab is the lightest useful teaching move, offer one. Start with a self-contained explanation and a short example so the reply still teaches without the lab. In a separate typebook-ui JSON fence use the appropriate exact shape below. Do not use a lab for text-only, translation-only, roleplay or quiz requests. Do not assume the learner opened it or made a choice.',
  ...labRegistry.map(entry => entry.rationale + '\n' + JSON.stringify(entry.sample)),
  'Use only the exact fields and IDs shown. Do not generate HTML, scripts or actions.',
].join('\n')
