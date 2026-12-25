export type Period = 'ended' | 'ongoing'
const subjects = {
  home: { prefix: 'I', past: 'lived in London', perfect: 'have lived in London', year: '2020', end: '2023' },
  study: { prefix: 'She', past: 'studied French', perfect: 'has studied French', year: '2021', end: '2024' },
} as const
export type TimeLab = { scene: keyof typeof subjects; start: Period }
export const defaultTimeLab: TimeLab = { scene: 'home', start: 'ended' }
export function parseTimeLab(raw: unknown): TimeLab | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null
  const value = raw as Record<string, unknown>
  if (Object.keys(value).length !== 2 || !Object.hasOwn(value, 'scene') || !Object.hasOwn(value, 'start')) return null
  const { scene, start } = value
  return (scene === 'home' || scene === 'study') && (start === 'ended' || start === 'ongoing') ? { scene, start } : null
}
export function timeExample(scene: TimeLab['scene'], period: Period) {
  const { prefix, past, perfect, year, end } = subjects[scene]
  const predicate = period === 'ended' ? past : perfect
  const time = period === 'ended' ? 'from ' + year + ' to ' + end : 'since ' + year
  return { prefix, predicate, time, year, end, sentence: `${prefix} ${predicate} ${time}.` }
}
