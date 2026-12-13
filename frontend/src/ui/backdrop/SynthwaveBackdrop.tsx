import { useEffect, useRef } from 'react'
import { cx } from '../design/cx'
import { SYNTHWAVE, startSynthwave } from './synthwaveScene'

/**
 * The animated synthwave scene behind the chat, under a dark veil so text stays easy to
 * read. Place it inside a `relative isolate` parent; it fills it and sits behind everything.
 */
export function SynthwaveBackdrop() {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current
    return canvas ? startSynthwave(canvas) : undefined
  }, [])
  return (
    <div
      aria-hidden
      data-testid="synthwave-backdrop"
      className="animate-fade-in pointer-events-none absolute inset-0 -z-10 overflow-hidden"
    >
      <canvas
        ref={ref}
        className={cx('block size-full', SYNTHWAVE.pixel && '[image-rendering:pixelated]')}
      />
      <div className="absolute inset-0 bg-ink-950" style={{ opacity: 1 - SYNTHWAVE.brightness }} />
    </div>
  )
}
