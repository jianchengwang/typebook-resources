import type {RouteRecordRaw} from 'vue-router'
import {routes as storybooks} from './storybooks/routes'

export const routes:RouteRecordRaw[] = [...storybooks, {
  path: '/companion/labs/:labId', name: 'official-lab', props: true,
  component: () => import('./OfficialLabPage.vue'),
  meta: {title: 'Learning Lab - TypeBook Fun'},
}]
export const navigation={'companion-books':'shelf','companion-book':'studio'} as const
export const titles={'companion-books':'Storybooks','companion-book':'Storybooks'} as const
