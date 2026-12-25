import {legacy} from './legacy.mjs'
import {reviewedLocale} from '../reviewed-identity.mjs'

export function reviewedOrbit(html, bundle, catalog) {
  return reviewedLocale(html, bundle, catalog, legacy)
}
