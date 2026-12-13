import { useEffect, useRef, useState } from 'react'
import { timeToken } from './timeToken'

/**
 * One clock for every glint on the screen (the question box's light, the synthwave button's
 * shine), so they flash at the same instant. It starts when the first glint appears, ticks
 * first after `--glint-delay`, then every `--glint-beat`, and stops when none is left.
 */
type Listener = (beat: number) => void
const listeners = new Set<Listener>()
let first: ReturnType<typeof setTimeout> | undefined
let repeat: ReturnType<typeof setInterval> | undefined
let beat = 0

function tick() {
  beat += 1
  for (const listener of listeners) listener(beat)
}

function subscribe(listener: Listener): () => void {
  listeners.add(listener)
  if (listeners.size === 1) {
    beat = 0
    first = setTimeout(() => {
      tick()
      repeat = setInterval(tick, timeToken('--glint-beat', 5000))
    }, timeToken('--glint-delay', 5000))
  }
  return () => {
    listeners.delete(listener)
    if (listeners.size === 0) {
      clearTimeout(first)
      clearInterval(repeat)
    }
  }
}

/**
 * Counts this glint's laps on the shared clock: it runs on the first tick and then every
 * `everyBeats` ticks, always on the clock's rhythm. While `paused`, it skips its turns and
 * picks the rhythm up again after, so it stays in step with the others. Remount the glint
 * with the count as its key to replay it.
 */
export function useGlint(everyBeats = 1, paused = false): number {
  const [lap, setLap] = useState(0)
  // Read on each tick, so pausing never unsubscribes: leaving and rejoining could restart
  // the clock and put this glint out of step with the others.
  const turn = useRef({ everyBeats, paused })
  useEffect(() => {
    turn.current = { everyBeats, paused }
  })
  useEffect(
    () =>
      subscribe((n) => {
        const { everyBeats: every, paused: skip } = turn.current
        if (!skip && (n - 1) % every === 0) setLap((count) => count + 1)
      }),
    [],
  )
  return lap
}
