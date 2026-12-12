import { useLayoutEffect, useRef, useState } from 'react'

const STROKE = 1.5

/**
 * A short light that runs once around its parent's rounded border. It follows the border
 * itself (an SVG outline with a moving dash), so it keeps one length and one speed on
 * every side, whatever the box's shape. Place it inside a `relative` parent; remount it
 * (change its key) to run it again.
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

  const inset = STROKE / 2
  const outline = size && {
    x: inset,
    y: inset,
    width: Math.max(size.width - STROKE, 0),
    height: Math.max(size.height - STROKE, 0),
    rx: Math.min(radius, (size.height - STROKE) / 2),
    pathLength: 100,
  }

  return (
    <svg
      ref={ref}
      aria-hidden
      data-testid="border-light"
      className="pointer-events-none absolute inset-0 size-full overflow-visible"
    >
      {outline && (
        <>
          <rect {...outline} className="border-light border-light-glow" />
          <rect {...outline} className="border-light" />
        </>
      )}
    </svg>
  )
}
