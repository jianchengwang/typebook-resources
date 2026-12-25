const locales = ['en', 'zh-CN', 'ja']
const encoder = new TextEncoder()

async function matches(value, ref) {
  if (!ref || value.byteLength !== ref.bytes || !/^[a-f0-9]{64}$/.test(ref.sha256)) return false
  const digest = await crypto.subtle.digest('SHA-256', value)
  const hex = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('')
  return hex === ref.sha256
}

// The caller chooses the known release(s), never the ZIP's name, slug, state,
// or author. Every actual byte must match before activating a reviewed binder.
export async function reviewedLocale(html, bundle, catalog, legacy = {}) {
  if (typeof html !== 'string' || html.length > 100000 || !Array.isArray(bundle) ||
      bundle.length !== 3 || new Set(bundle.map(item => item.name)).size !== 3) return
  const source = encoder.encode(html)
  for (const locale of locales) {
    for (const entry of [catalog && {source:catalog.sources[locale], files:catalog.files[locale]}, legacy[locale]]) {
      if (!entry || !await matches(source, entry.source) || entry.files.length !== 3) continue
      const valid = await Promise.all(entry.files.map(ref => {
        const a = bundle.find(item => item.name === ref.name)
        if (!a || a.kind !== ref.kind || typeof a.data !== 'string') return false
        if (a.kind === 'text') return a.data.length <= 32768 && matches(encoder.encode(a.data), ref.body)
        const prefix = 'data:image/png;base64,'
        if (a.kind !== 'image' || !a.data.startsWith(prefix) || a.data.length > 140000) return false
        const encoded=a.data.slice(prefix.length)
        if (encoded.length !== 4*Math.ceil(ref.body.bytes/3)) return false
        try {
          const binary=atob(encoded)
          return btoa(binary)===encoded && matches(Uint8Array.from(binary,c=>c.charCodeAt(0)), ref.body)
        }
        catch { return false }
      }))
      if (valid.every(Boolean)) return locale
    }
  }
}
