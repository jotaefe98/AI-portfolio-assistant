import { useLayoutEffect, useRef, useState } from 'react'

/** The box's outline is a 1px ring just outside its edge; the light is drawn over it. */
const RING = 1

/**
 * A short light that runs once around its parent's rounded outline. It follows the outline
 * itself (an SVG shape with a moving dash), so it keeps one length and one speed on every
 * side, and it is exactly as wide as the outline. Place it inside a `relative` parent;
 * remount it (change its key) to run it again.
 */
export function BorderLight({ radius }: { radius: number }) {
  const ref = useRef<SVGSVGElement>(null)
  const [size, setSize] = useState<{ width: number; height: number } | null>(null)

  useLayoutEffect(() => {
    const parent = ref.current?.parentElement
    if (!parent) return
    const measure = () => setSize({ width: parent.offsetWidth, height: parent.offsetHeight })
    measure()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(measure)
    observer.observe(parent)
    return () => observer.disconnect()
  }, [])

  // The centre line of the ring: half a ring outside the box's edge.
  const half = RING / 2
  const outline = size && {
    x: -half,
    y: -half,
    width: size.width + RING,
    height: size.height + RING,
    rx: Math.min(radius, size.height / 2) + half,
    pathLength: 100,
  }

  return (
    <svg
      ref={ref}
      aria-hidden
      data-testid="border-light"
      className="pointer-events-none absolute inset-0 size-full overflow-visible"
    >
      {outline && <rect {...outline} className="border-light" />}
    </svg>
  )
}
