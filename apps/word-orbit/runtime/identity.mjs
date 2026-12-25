import { legacy } from './legacy.mjs'

const files = ['data.json','examples.json','cover.png']
const locales = ['en','zh-CN','ja']
const encoder = new TextEncoder()

async function matches(value, ref) {
  if (!ref || value.byteLength !== ref.bytes || !/^[a-f0-9]{64}$/.test(ref.sha256)) return false
  const digest = await crypto.subtle.digest('SHA-256', value)
  return Array.from(new Uint8Array(digest), b=>b.toString(16).padStart(2,'0')).join('') === ref.sha256
}

// Hash the actual bytes, never use declared identity, source path or the
// installed slug as authority. It also accepts unchanged copies of a release.
export async function reviewedOrbit(html, bundle, catalog) {
  if (typeof html !== 'string' || html.length > 100000 || !Array.isArray(bundle) ||
      bundle.length !== 3 || new Set(bundle.map(a=>a.name)).size !== files.length) return
  const source = encoder.encode(html)
  for (const locale of locales) {
    for (const entry of [catalog && {source: catalog.sources[locale], files: catalog.files[locale]}, legacy[locale]]) {
      if (!entry || !await matches(source, entry.source) || entry.files.length!==3) continue
      const valid = await Promise.all(files.map(async name=>{
        const a = bundle.find(item=>item.name === name)
        const ref = entry.files.find(item=>item.name === name)
        if (!a || !ref || a.kind!==ref.kind || typeof a.data!=='string') return false
        if (a.kind==='text') return a.data.length < 32768 && await matches(encoder.encode(a.data), ref.body)
        if (!a.data.startsWith('data:image/png;base64,') || a.data.length > 140000) return false
        const encoded=a.data.slice(22)
        if(!/^[A-Za-z0-9+/]+={0,2}$/.test(encoded))return false
        try { return await matches(Uint8Array.from(atob(encoded), c=>c.charCodeAt(0)), ref.body) }
        catch { return false }
      }))
      if(valid.every(Boolean))return locale
    }
  }
}
