// A chat lesson selects one reviewed scene and its starting position. It cannot
// supply a URL, script, drawing, template, action name, or network capability.
export const placementIds = ['on', 'in', 'under'] as const
export type Placement = typeof placementIds[number]
export const sceneIds = ['key-box', 'apple-basket', 'ball-crate'] as const
export type Scene = typeof sceneIds[number]
export type PositionLab = { scene: Scene; start: Placement }
export const sceneObjects: Record<Scene, readonly [string, string]> = {
  'key-box': ['key', 'box'],
  'apple-basket': ['apple', 'basket'],
  'ball-crate': ['ball', 'crate'],
}
export const defaultPositionLab: PositionLab = { scene: 'key-box', start: 'in' }
export const pose: Record<Placement, number> = { on: 28, in: 50, under: 80 }
const fields = ['scene', 'start'] as const
export function parsePositionLab(raw: unknown): PositionLab | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null
  const value = raw as Record<string, unknown>
  if (Object.keys(value).length !== fields.length || !fields.every(k => Object.hasOwn(value, k))) return null
  const scene = sceneIds.find(id => id === value.scene)
  const start = placementIds.find(id => id === value.start)
  return scene && start ? { scene, start } : null
}
export function positionSentence(scene: Scene, at: Placement) {
  const [item, anchor] = sceneObjects[scene]
  return `The ${item} is ${at} the ${anchor}.`
}
