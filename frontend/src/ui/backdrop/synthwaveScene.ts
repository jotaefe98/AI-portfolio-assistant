/**
 * The synthwave scene behind the chat, drawn in code on a canvas: a dark violet sky with
 * stars, a striped sun, low-poly mountains that dip in front of it, a neon grid floor with a
 * road rolling towards the viewer, and palms lining the road. No images are used.
 */

/** Tune the scene here. */
export const SYNTHWAVE = {
  /** 8-bit look: drawn small and scaled up unsmoothed. */
  pixel: true,
  /** In the 8-bit look, the scene is at least this many dots across: a quarter of the
   * width on wide screens, finer on narrow ones so phones do not get huge blocks. */
  pixelDetail: 280,
  /** How much of the scene shows through the dark veil, 0 to 1. */
  brightness: 0.45,
  /** How fast the floor and palms move, 0 (still) to 1. */
  speed: 0.3,
} as const

/** The scene's own shape: change these to restyle it. */
const SUN_SIZE = 0.22 // of the shorter side
const HORIZON = 0.6 // of the height, from the top
const SPREAD = 0.11 // gap between grid columns at the bottom edge, of the width
const ROAD = 6 // the road's edges are this many columns from the centre; no columns past them
const ROLL = 0.9 // grid rows per second at speed 1, before the speed factor
const PALM_GAP = 1.6 // palms per side, in grid rows apart
const PALM_FAR = 13 // palms appear this many rows away
const PALM_HEIGHT = 0.5 // a palm one row away is this share of the height
const SKY = ['#090620', '#1a0b3d', '#3d1260', '#7a1f72']
const PALM_COLOUR = '#12061f'

interface Point {
  x: number
  y: number
}
interface RidgePoint {
  x: number
  h: number
}
interface Peak {
  k: number
  lean: number
  inner: number
}
interface Range {
  pts: RidgePoint[]
  peaks: Peak[]
  valleys: number[]
  lift: number
  fill: string
  edge: string
  glow: number
}
interface Star {
  x: number
  y: number
  r: number
  p: number
}

/** A seeded random, so the mountains and stars are the same on every frame and resize. */
function seeded(seed: number): () => number {
  let s = seed
  return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646
}

/**
 * A jagged ridge by midpoint displacement (each split nudges the middle up or down, by less
 * at every level), riding on a few sharp summits on each side of the sun so it never goes
 * flat. Peaks and valleys are the ridge's local highs and lows; facets run between them.
 */
function buildRidge(seed: number, levels: number, rough: number, base: number) {
  const rand = seeded(seed)
  let pts: RidgePoint[] = [
    { x: -0.05, h: base * (0.5 + rand()) },
    { x: 1.05, h: base * (0.5 + rand()) },
  ]
  let amp = base * 1.6
  for (let l = 0; l < levels; l++) {
    const next = [pts[0]]
    for (let k = 1; k < pts.length; k++) {
      const a = pts[k - 1]
      const b = pts[k]
      const t = 0.35 + rand() * 0.3
      const h = a.h + (b.h - a.h) * t + (rand() - 0.45) * amp
      next.push({ x: a.x + (b.x - a.x) * t, h: Math.max(0.004, h) }, b)
    }
    pts = next
    amp *= rough
  }
  const summits: { c: number; h: number; w: number }[] = []
  for (const side of [0, 1]) {
    for (let n = 0; n < 4; n++) {
      const c = side ? 0.6 + rand() * 0.42 : -0.02 + rand() * 0.42
      summits.push({ c, h: base * (1.1 + rand() * 1.4), w: 0.05 + rand() * 0.07 })
    }
  }
  const envelope = (x: number) =>
    Math.max(base * 0.3, ...summits.map((m) => m.h * (1 - Math.abs(x - m.c) / m.w)))
  pts = pts.map((p) => ({ x: p.x, h: envelope(p.x) * 0.75 + p.h * 0.45 }))
  const peaks: Peak[] = []
  const valleys = [0]
  for (let k = 1; k < pts.length - 1; k++) {
    if (pts[k].h > pts[k - 1].h && pts[k].h >= pts[k + 1].h) {
      peaks.push({ k, lean: rand() - 0.5, inner: 0.25 + rand() * 0.35 })
    }
    if (pts[k].h < pts[k - 1].h && pts[k].h <= pts[k + 1].h) valleys.push(k)
  }
  valleys.push(pts.length - 1)
  return { pts, peaks, valleys }
}

const RANGES: Range[] = [
  // A fainter, taller range behind, for depth; then the front range with glowing edges.
  { ...buildRidge(11, 6, 0.62, 0.05), lift: 1.35, fill: '#241045', edge: 'rgba(255, 120, 200, 0.28)', glow: 0 },
  { ...buildRidge(7, 6, 0.62, 0.045), lift: 1, fill: '#1a0934', edge: 'rgba(255, 140, 70, 0.85)', glow: 6 },
]

const STARS: Star[] = (() => {
  const rand = seeded(3)
  return Array.from({ length: 140 }, () => ({
    x: rand(),
    y: rand() * 0.55,
    r: rand() * 1.2 + 0.3,
    p: rand() * 6.28,
  }))
})()

/** Draws the scene on a canvas, sized to the canvas's box, until stopped. */
export function startSynthwave(canvas: HTMLCanvasElement, settings = SYNTHWAVE): () => void {
  const context = canvas.getContext('2d')
  if (!context) return () => {}
  const ctx = context
  const reduceMotion =
    typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

  let W = 0
  let H = 0
  let scale = 1
  function resize() {
    const width = Math.max(1, canvas.clientWidth)
    scale = settings.pixel
      ? Math.min(1, Math.max(0.25, settings.pixelDetail / width))
      : Math.min(devicePixelRatio || 1, 2)
    W = Math.max(1, Math.round(width * scale))
    H = Math.max(1, Math.round(canvas.clientHeight * scale))
    canvas.width = W
    canvas.height = H
  }

  function sky(horizon: number) {
    const g = ctx.createLinearGradient(0, 0, 0, horizon)
    SKY.forEach((c, i) => g.addColorStop(i / (SKY.length - 1), c))
    ctx.fillStyle = g
    ctx.fillRect(0, 0, W, horizon)
  }

  function starfield(seconds: number) {
    for (const s of STARS) {
      const a = 0.35 + 0.35 * Math.sin(seconds * 1.5 + s.p)
      ctx.fillStyle = `rgba(255, 230, 255, ${a})`
      const size = Math.max(1, s.r * scale * (settings.pixel ? 4 : 1))
      ctx.fillRect(s.x * W, s.y * H, size, size)
    }
  }

  // The sun: a warm gradient disc cut by stripes that slowly drift down.
  function sun(cx: number, horizon: number, r: number, t: number) {
    ctx.save()
    ctx.beginPath()
    ctx.arc(cx, horizon - r * 0.35, r, 0, Math.PI * 2)
    ctx.clip()
    const g = ctx.createLinearGradient(0, horizon - r * 1.35, 0, horizon + r * 0.65)
    g.addColorStop(0, '#ffe08a')
    g.addColorStop(0.45, '#ff8a5c')
    g.addColorStop(1, '#ff2d95')
    ctx.fillStyle = g
    ctx.fillRect(cx - r, horizon - r * 1.4, r * 2, r * 2)
    ctx.fillStyle = SKY[3]
    // Stripes sized by the sun, not the screen: each takes a growing share of its gap
    // (thin at the top, thicker below) and never fills it, so every line shows.
    const gap = r * 0.13
    const drift = (t * gap * 0.4) % gap
    for (let i = 0; i < 9; i++) {
      const y = horizon - r + i * gap + drift
      const h = gap * (0.15 + i * 0.07)
      if (y <= horizon - r * 1.05) continue
      // In the 8-bit look, whole dots only, so a stripe keeps its thickness as it drifts.
      if (settings.pixel) ctx.fillRect(cx - r, Math.round(y), r * 2, Math.max(1, Math.round(h)))
      else ctx.fillRect(cx - r, y, r * 2, h)
    }
    ctx.restore()
    if (!settings.pixel) {
      const y = horizon - r * 0.35
      const glow = ctx.createRadialGradient(cx, y, r * 0.8, cx, y, r * 2.2)
      glow.addColorStop(0, 'rgba(255, 60, 160, 0.25)')
      glow.addColorStop(1, 'rgba(255, 60, 160, 0)')
      ctx.fillStyle = glow
      ctx.fillRect(0, 0, W, horizon)
    }
  }

  // How tall the mountains may be at x (0-1): full at the sides, a low ridge before the sun.
  function mountainShape(x: number) {
    const sunHalf = (Math.min(W, H) * SUN_SIZE) / W
    const away = Math.abs(x - 0.5) / sunHalf
    const ease = Math.min(1, Math.max(0, (away - 0.35) / 1.1))
    return 0.22 + 0.98 * ease * ease * (3 - 2 * ease)
  }

  function mountainRange(range: Range, horizon: number) {
    const { pts, peaks, valleys } = range
    const px = (v: number) => v * W
    const hs = pts.map((p) => p.h * range.lift * mountainShape(p.x))
    const py = (k: number) => horizon - hs[k] * H
    const valleyBefore = (k: number) => valleys.filter((v) => v < k).at(-1) ?? 0
    const valleyAfter = (k: number) => valleys.find((v) => v > k) ?? pts.length - 1
    const inner = (p: Peak): Point => ({
      x: px(pts[p.k].x + p.lean * 0.025),
      y: horizon - hs[p.k] * p.inner * H,
    })
    ctx.fillStyle = range.fill
    ctx.beginPath()
    ctx.moveTo(0, horizon)
    pts.forEach((p, k) => ctx.lineTo(px(p.x), py(k)))
    ctx.lineTo(W, horizon)
    ctx.closePath()
    ctx.fill()
    // A shaded facet on the left of each peak, so the faces read as lit from the sun.
    ctx.fillStyle = 'rgba(0, 0, 0, 0.22)'
    for (const p of peaks) {
      const q = inner(p)
      const v = valleyBefore(p.k)
      ctx.beginPath()
      ctx.moveTo(px(pts[p.k].x), py(p.k))
      ctx.lineTo(q.x, q.y)
      ctx.lineTo(px(pts[v].x), py(v))
      ctx.closePath()
      ctx.fill()
    }
    ctx.strokeStyle = range.edge
    ctx.lineWidth = settings.pixel ? 1 : scale
    if (!settings.pixel && range.glow) {
      ctx.shadowColor = '#ff7a3c'
      ctx.shadowBlur = range.glow * scale
    }
    ctx.beginPath()
    pts.forEach((p, k) => (k ? ctx.lineTo(px(p.x), py(k)) : ctx.moveTo(px(p.x), py(k))))
    for (const p of peaks) {
      if (hs[p.k] < 0.012) continue // tiny bumps get no facets
      const q = inner(p)
      const a = valleyBefore(p.k)
      const b = valleyAfter(p.k)
      ctx.moveTo(px(pts[p.k].x), py(p.k))
      ctx.lineTo(q.x, q.y)
      ctx.moveTo(px(pts[a].x), py(a))
      ctx.lineTo(q.x, q.y)
      ctx.lineTo(px(pts[b].x), py(b))
      ctx.moveTo(q.x, q.y)
      ctx.lineTo(q.x + p.lean * 0.02 * W, horizon)
    }
    ctx.stroke()
    ctx.shadowBlur = 0
  }

  // The floor: grid rows rolling towards the viewer; columns only on the road.
  function floor(cx: number, horizon: number, t: number) {
    const g = ctx.createLinearGradient(0, horizon, 0, H)
    g.addColorStop(0, '#2a0a45')
    g.addColorStop(1, '#0a0620')
    ctx.fillStyle = g
    ctx.fillRect(0, horizon, W, H - horizon)
    const depth = H - horizon
    ctx.lineWidth = settings.pixel ? 1 : 1.4 * scale
    if (!settings.pixel) {
      ctx.shadowColor = '#ff3cc8'
      ctx.shadowBlur = 8 * scale
    }
    // At distance d a row sits at horizon + depth / d.
    const roll = (t * ROLL) % 1
    for (let k = 1; k < 36; k++) {
      const d = k - roll
      if (d <= 0.05) continue
      const y = horizon + depth / d
      if (y > H) continue
      ctx.strokeStyle = `rgba(255, 60, 200, ${Math.min(1, 1.6 / d)})`
      ctx.beginPath()
      ctx.moveTo(0, Math.round(y) + 0.5)
      ctx.lineTo(W, Math.round(y) + 0.5)
      ctx.stroke()
    }
    const spread = W * SPREAD
    const column = ctx.createLinearGradient(0, horizon, 0, H)
    column.addColorStop(0, 'rgba(120, 90, 255, 0)')
    column.addColorStop(0.25, 'rgba(160, 90, 255, 0.55)')
    column.addColorStop(1, 'rgba(255, 60, 200, 0.95)')
    ctx.strokeStyle = column
    for (let j = -(ROAD - 1); j <= ROAD - 1; j++) {
      ctx.beginPath()
      ctx.moveTo(cx + j * spread * 0.02, horizon)
      ctx.lineTo(cx + j * spread, H)
      ctx.stroke()
    }
    // The road's edges, brighter, which the palms line.
    ctx.lineWidth = settings.pixel ? 2 : 2.2 * scale
    ctx.strokeStyle = 'rgba(255, 170, 240, 0.95)'
    for (const side of [-1, 1]) {
      ctx.beginPath()
      ctx.moveTo(cx + side * ROAD * spread * 0.02, horizon)
      ctx.lineTo(cx + side * ROAD * spread, H)
      ctx.stroke()
    }
    ctx.shadowBlur = 0
    ctx.fillStyle = 'rgba(255, 120, 220, 0.9)'
    ctx.fillRect(0, horizon - Math.max(1, scale), W, Math.max(1, scale * 1.5))
  }

  // A palm: a curved, tapering trunk and a crown of feathered fronds (a drooping stem with
  // leaflets on both sides, shorter towards the tip), swaying a little.
  function palm(x: number, base: number, height: number, lean: number, t: number, phase: number) {
    const sway = Math.sin(t * 0.7 + phase) * 0.025
    const top = { x: x + (lean + sway) * height, y: base - height }
    const ctrl = { x: x + lean * height * 0.1, y: base - height * 0.6 }
    const bend = (s: number, a: Point, m: Point, b: Point): Point => ({
      x: (1 - s) ** 2 * a.x + 2 * (1 - s) * s * m.x + s ** 2 * b.x,
      y: (1 - s) ** 2 * a.y + 2 * (1 - s) * s * m.y + s ** 2 * b.y,
    })
    const foot = { x, y: base }
    ctx.strokeStyle = PALM_COLOUR
    ctx.fillStyle = PALM_COLOUR
    ctx.lineCap = 'round'
    const thin = settings.pixel ? 1 : 0.6 * scale
    for (let i = 0; i < 14; i++) {
      const a = bend(i / 14, foot, ctrl, top)
      const b = bend((i + 1) / 14, foot, ctrl, top)
      ctx.lineWidth = Math.max(thin, height * (0.04 - (i / 14) * 0.02))
      ctx.beginPath()
      ctx.moveTo(a.x, a.y)
      ctx.lineTo(b.x, b.y)
      ctx.stroke()
    }
    const fronds = 12
    const stems: [Point, Point][] = []
    const leaves = new Path2D()
    for (let i = 0; i < fronds; i++) {
      const fan = (i / (fronds - 1) - 0.5) * Math.PI * 1.75
      const angle = -Math.PI / 2 + fan + sway * 3 + Math.sin(t * 1.1 + phase + i) * 0.025
      const len = height * (0.3 + 0.07 * Math.sin(i * 2.3 + phase))
      const dx = Math.cos(angle)
      const dy = Math.sin(angle)
      const end = { x: top.x + dx * len, y: top.y + dy * len * 0.55 + len * 0.5 * Math.abs(dx) }
      const mid = { x: top.x + dx * len * 0.55, y: top.y + dy * len * 0.5 - len * 0.12 }
      stems.push([mid, end])
      for (let s = 0.1; s < 0.97; s += 0.065) {
        const p = bend(s, top, mid, end)
        let tx = 2 * (1 - s) * (mid.x - top.x) + 2 * s * (end.x - mid.x)
        let ty = 2 * (1 - s) * (mid.y - top.y) + 2 * s * (end.y - mid.y)
        const tl = Math.hypot(tx, ty) || 1
        tx /= tl
        ty /= tl
        const leaf = len * 0.2 * (1 - s * 0.75)
        for (const side of [-1, 1]) {
          // Out to the side, a little towards the tip, and hanging down.
          let lx = -ty * side * 0.75 + tx * 0.45
          let ly = tx * side * 0.75 + ty * 0.45 + 0.55
          const l = Math.hypot(lx, ly) || 1
          lx /= l
          ly /= l
          leaves.moveTo(p.x, p.y)
          leaves.lineTo(p.x + lx * leaf, p.y + ly * leaf)
        }
      }
    }
    ctx.lineWidth = Math.max(thin, height * 0.009)
    ctx.beginPath()
    for (const [mid, end] of stems) {
      ctx.moveTo(top.x, top.y)
      ctx.quadraticCurveTo(mid.x, mid.y, end.x, end.y)
    }
    ctx.stroke()
    ctx.lineWidth = Math.max(thin, height * 0.006)
    ctx.stroke(leaves)
    ctx.beginPath()
    ctx.arc(top.x, top.y + height * 0.015, Math.max(1, height * 0.025), 0, Math.PI * 2)
    ctx.fill()
  }

  // Palms line both sides of the road and move with it: small and faint at the horizon,
  // growing as they pass. Far ones first, so near ones are drawn over them.
  function roadPalms(cx: number, horizon: number, t: number) {
    const depth = H - horizon
    const spread = W * SPREAD
    const shift = (t * ROLL) % PALM_GAP
    for (let k = Math.ceil(PALM_FAR / PALM_GAP) + 1; k >= 0; k--) {
      const d = k * PALM_GAP + PALM_GAP - shift
      if (d > PALM_FAR || d < 0.3) continue
      ctx.globalAlpha = Math.min(1, (PALM_FAR - d) / 3)
      for (const side of [-1, 1]) {
        const x = cx + (side * (ROAD + 0.55) * spread) / d
        palm(x, horizon + depth / d, (H * PALM_HEIGHT) / d, side * 0.07, t, k * 1.7 + side)
      }
    }
    ctx.globalAlpha = 1
  }

  let frameId = 0
  function frame(ms: number) {
    const t = reduceMotion ? 0 : (ms / 1000) * settings.speed * 2
    const horizon = Math.round(H * HORIZON)
    const cx = W / 2
    ctx.clearRect(0, 0, W, H)
    sky(horizon)
    starfield(reduceMotion ? 0 : ms / 1000)
    sun(cx, horizon, Math.min(W, H) * SUN_SIZE, t)
    for (const range of RANGES) mountainRange(range, horizon)
    floor(cx, horizon, t)
    roadPalms(cx, horizon, t)
    // With reduced motion, one still frame is enough (redrawn on resize).
    if (!reduceMotion) frameId = requestAnimationFrame(frame)
  }

  resize()
  frameId = requestAnimationFrame(frame)
  const observer =
    typeof ResizeObserver === 'undefined'
      ? null
      : new ResizeObserver(() => {
          resize()
          if (reduceMotion) frameId = requestAnimationFrame(frame)
        })
  observer?.observe(canvas)
  return () => {
    cancelAnimationFrame(frameId)
    observer?.disconnect()
  }
}
