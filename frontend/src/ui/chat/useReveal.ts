import { useEffect, useState } from 'react'

/** How long a reveal takes: about 4 ms a character, never under 0.4 s or over 1.8 s. */
export function revealDuration(length: number): number {
  return Math.min(1800, Math.max(400, length * 4))
}

function prefersReducedMotion(): boolean {
  // No matchMedia (tests, old browsers): show the text at once.
  return typeof matchMedia !== 'function' || matchMedia('(prefers-reduced-motion: reduce)').matches
}

/**
 * How many characters of `text` to show. A new answer arrives whole (there is no
 * streaming), but it is written out quickly, as if streamed; anything else shows at once.
 * `onGrow` runs as the text grows, to keep it in view.
 */
export function useReveal(text: string, reveal: boolean, onGrow?: () => void): number {
  const [shown, setShown] = useState(() => (reveal && !prefersReducedMotion() ? 0 : text.length))

  useEffect(() => {
    if (shown >= text.length) return
    const duration = revealDuration(text.length)
    const start = performance.now() - (shown / text.length) * duration
    let frame = 0
    const step = (now: number) => {
      const next = Math.min(text.length, Math.ceil(((now - start) / duration) * text.length))
      setShown(next)
      onGrow?.()
      if (next < text.length) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
    // Runs once per text: `shown` only seeds where a resumed reveal starts.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text])

  return shown
}
