import { useId } from 'react'
import { cx } from '../design/cx'
import { useGlint } from '../design/useGlint'

/**
 * The small button that turns the synthwave background on and off: a palm in front of a
 * striped neon sun. On every tick of the shared glint clock (with the question box's light)
 * a light sweeps across it and a sparkle pops at its corner, so it is noticed.
 */
export function SynthwaveToggle({ on, onToggle }: { on: boolean; onToggle: () => void }) {
  const lap = useGlint()
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-pressed={on}
      aria-label="Synthwave background"
      title={on ? 'Turn off the synthwave background' : 'Turn on the synthwave background'}
      className={cx(
        'relative grid size-11 shrink-0 place-items-center rounded-full transition-[background-color,box-shadow] duration-300 hover:bg-ink-800',
        on && 'bg-ink-850 shadow-[0_0_0_1px_rgb(255_90_200/0.55),0_0_18px_rgb(255_60_200/0.35)]',
      )}
    >
      <span className="relative grid size-8 place-items-center overflow-hidden rounded-full ring-1 ring-[#ff5ac8]/50">
        <PalmSunset className="size-8" />
        {lap > 0 && (
          <span
            key={lap}
            data-testid="synthwave-glint"
            className="animate-synthwave-shine pointer-events-none absolute inset-y-0 -left-1/2 w-1/2 bg-gradient-to-r from-transparent via-white/60 to-transparent"
          />
        )}
      </span>
      {lap > 0 && (
        <Sparkle
          key={lap}
          className="animate-synthwave-sparkle pointer-events-none absolute top-1 right-1 size-3 text-white"
        />
      )}
    </button>
  )
}

function PalmSunset({ className }: { className?: string }) {
  const id = useId()
  return (
    <svg viewBox="0 0 24 24" aria-hidden className={className}>
      <defs>
        <linearGradient id={`${id}-sky`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#1a0b3d" />
          <stop offset="1" stopColor="#7a1f72" />
        </linearGradient>
        <linearGradient id={`${id}-sun`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffe08a" />
          <stop offset="0.55" stopColor="#ff8a5c" />
          <stop offset="1" stopColor="#ff2d95" />
        </linearGradient>
        <mask id={`${id}-stripes`}>
          <rect width="24" height="24" fill="white" />
          <rect y="12.4" width="24" height="0.8" fill="black" />
          <rect y="14.3" width="24" height="1" fill="black" />
          <rect y="16.2" width="24" height="1.2" fill="black" />
        </mask>
      </defs>
      {/* A tiny version of the scene: sky, a striped sun on the horizon, a palm before it. */}
      <rect width="24" height="24" fill={`url(#${id}-sky)`} />
      <path d="M4.5 18a7.5 7.5 0 0 1 15 0z" fill={`url(#${id}-sun)`} mask={`url(#${id}-stripes)`} />
      <rect y="18" width="24" height="6" fill="#12061f" />
      <path d="M0 18h24" stroke="#ff5ac8" strokeWidth="0.9" />
      <path d="M12 18 6 24M12 18l6 6M12 18v6" stroke="#ff5ac8" strokeWidth="0.5" opacity="0.7" />
      <g fill="#0b0618" stroke="#0b0618" strokeLinecap="round" strokeLinejoin="round">
        <path d="M16.6 19.5c-.1-3.8-.9-7-2.5-9.7" fill="none" strokeWidth="1.2" />
        <path d="M14.1 9.8c-2.1-1.8-5-2.1-7.5-1 2.5-.2 4.5.4 6.1 1.9z" strokeWidth=".6" />
        <path d="M14.1 9.8c-1.2-2.5-3.7-3.8-6.3-3.8 2.1.7 3.8 2 5 4z" strokeWidth=".6" />
        <path d="M14.1 9.8c.3-2.6 2.1-4.6 4.6-5.3-1.7 1.4-2.8 3.3-3.3 5.5z" strokeWidth=".6" />
        <path d="M14.1 9.8c2.3-1.2 5.1-1.1 7.2.5-2.3-.5-4.4-.1-6.3 1z" strokeWidth=".6" />
        <path d="M14.1 9.8c1.8.7 3.2 2.3 3.5 4.3-.9-1.5-2.3-2.5-3.8-2.9z" strokeWidth=".6" />
        <path d="M14.1 9.8c-1.7.2-3.2 1.4-3.7 2.9 1-1 2.3-1.7 3.7-1.9z" strokeWidth=".6" />
      </g>
    </svg>
  )
}

function Sparkle({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 12 12" aria-hidden className={className}>
      <path d="M6 0l1.2 4.8L12 6 7.2 7.2 6 12 4.8 7.2 0 6l4.8-1.2z" fill="currentColor" />
    </svg>
  )
}
