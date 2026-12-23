import { isGalleryImageDataUrl, MAX_GALLERY_IMAGE_BYTES } from '../../../utils/localGallery'

/** The storage signature alone cannot prove a local file decodes. Keep the
 * current artwork until the same browser used for export can decode it. */
export function readStoryArt(source: File | string, signal: AbortSignal): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    const image = new Image()
    const invalid = 'Use a valid PNG, JPEG, WebP or GIF image up to 20 MB.'
    const unreadable = 'Could not load the selected image.'
    let done = false
    const timeout = setTimeout(fail, 15000)
    function finish() {
      done = true
      clearTimeout(timeout)
      signal.removeEventListener('abort', fail)
      if (reader.readyState === FileReader.LOADING) reader.abort()
      image.removeAttribute('src')
    }
    function fail() {
      if (done) return
      finish()
      reject(new Error(unreadable))
    }
    function invalidFile() {
      finish()
      reject(new Error(invalid))
    }
    async function decode(value: unknown) {
      if (done) return
      if (!isGalleryImageDataUrl(value)) return invalidFile()
      try {
        image.src = value
        await image.decode()
        if (done) return
        if (!image.naturalWidth || !image.naturalHeight) return fail()
        finish()
        resolve(value)
      } catch { fail() }
    }
    if (signal.aborted) return fail()
    signal.addEventListener('abort', fail, {once: true})
    if (typeof source === 'string') { void decode(source); return }
    if (!source || source.size > MAX_GALLERY_IMAGE_BYTES || !source.size) return invalidFile()
    reader.onload = () => { void decode(reader.result) }
    reader.onerror = fail
    try { reader.readAsDataURL(source) } catch { fail() }
  })
}
