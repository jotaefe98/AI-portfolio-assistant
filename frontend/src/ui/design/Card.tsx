import type { HTMLAttributes } from 'react'
import { cx } from './cx'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  tone?: 'surface' | 'gradient'
}

/** A large rounded surface. The gradient tone is for the one card that should stand out. */
export function Card({ tone = 'surface', className, ...props }: CardProps) {
  return (
    <div
      className={cx(
        'rounded-card p-5',
        tone === 'gradient'
          ? 'bg-brand-gradient text-white shadow-xl shadow-violet/20'
          : 'bg-ink-850 ring-1 ring-line/70',
        className,
      )}
      {...props}
    />
  )
}
