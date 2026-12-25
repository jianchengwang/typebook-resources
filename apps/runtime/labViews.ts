import type { Component } from 'vue'
import type { LabLesson } from './labs'

// UI-only side of the registry. The lab data validators also run in the
// backup worker and CLI, and must not import code compiled by Vue.
export const labViews: Record<LabLesson['app'], () => Promise<{ default: Component }>> = {
  'position-lab': () => import('./position-lab/PositionLab.vue'),
  'time-lab': () => import('./time-lab/TimeLab.vue'),
}
