// Both playback and the MP4 timeline use the same short sheet of paper.
// Filtered friction, a few fibre crackles, then a low settling tap.
export function paperRustle() {
  const rate = 24000
  const buffer = new AudioBuffer({ numberOfChannels: 1, sampleRate: rate, length: 15000 })
  const data = buffer.getChannelData(0)
  let low = 0, mid = 0, flutter = 0
  for (let i = 0; i < data.length; i++) {
    const t = i / rate
    const noise = Math.random() * 2 - 1
    const peak = (at: number, width: number) => Math.exp(-(((t - at) / width) ** 2))
    const motion = peak(.11,.048) * .55 + peak(.29,.12) + peak(.49,.045) * .85
    low += .045 * (noise - low)
    mid += (.18 + .29 * motion) * (noise - mid)
    flutter += .009 * (noise - flutter)
    const crackle = peak(.076,.005) + peak(.167,.009) + peak(.454,.006)
    data[i] = Math.sin(Math.PI * i / data.length) * (
      (mid - low) * motion * (.16 + flutter * .55) + noise * crackle * .08 +
      peak(.5,.026) * (low * .42 + .055 * Math.sin(t * 720)))
  }
  return buffer
}

// Project a curled sheet along an oblique crease. Only the lifted edge
// bends; the flat illustration retains its original scale.
export function turnArtwork(ctx: CanvasRenderingContext2D, old: HTMLCanvasElement, progress: number) {
  if (progress >= 1) return
  const {width:w, height:h} = old
  const t = .5 - .5 * Math.cos(progress * Math.PI)
  const lift = Math.sin(Math.PI * t)
  const edge = w * (1 - t)
  const tilt = -.18 * lift * w / h
  const curl = w * .14 * lift
  ctx.save()
  ctx.beginPath()
  ctx.moveTo(0,0)
  ctx.lineTo(edge - tilt*h/2,0)
  ctx.lineTo(edge + tilt*h/2,h)
  ctx.lineTo(0,h)
  ctx.clip()
  ctx.drawImage(old,0,0)
  ctx.restore()
  ctx.save()
  ctx.transform(1,0,tilt,1,edge - tilt*h/2,0)
  const shadow = ctx.createLinearGradient(0,0,curl*1.3,0)
  shadow.addColorStop(0,'rgba(38,25,14,.38)')
  shadow.addColorStop(1,'transparent')
  ctx.fillStyle=shadow
  ctx.fillRect(0,0,curl*1.3,h)
  const paper=ctx.createLinearGradient(-curl,0,curl*.28,0)
  paper.addColorStop(0,'#b6a68e')
  paper.addColorStop(.12,'#e4d7bd')
  paper.addColorStop(.62,'#fffdf3')
  paper.addColorStop(.88,'#eee3ca')
  paper.addColorStop(1,'#877863')
  ctx.beginPath()
  ctx.moveTo(-curl,h*.025*lift)
  ctx.quadraticCurveTo(-curl*.52,h*.5,-curl,h)
  ctx.lineTo(0,h)
  ctx.quadraticCurveTo(curl*.52,h*.5,0,0)
  ctx.closePath()
  ctx.shadowBlur=curl*.18
  ctx.shadowColor='rgba(37,24,8,.38)'
  ctx.fillStyle=paper
  ctx.fill()
  ctx.restore()
}
