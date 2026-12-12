import type { ButtonHTMLAttributes } from 'react'
import { cx } from './cx'

interface ChipProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  selected?: boolean
}

/** An outlined pill, filled white when chosen. Used for suggested questions and sources. */
export function Chip({ selected = false, className, type = 'button', ...props }: ChipProps) {
  return (
    <button
      type={type}
      aria-pressed={selected}
      className={cx(
        'inline-flex min-h-10 items-center gap-1.5 rounded-full px-4 py-2 text-left text-sm',
        'transition-colors duration-150',
        selected
          ? 'bg-fg text-ink-950'
          : 'text-fg ring-1 ring-fg-subtle/60 hover:bg-ink-800 hover:ring-fg-muted',
        className,
      )}
      {...props}
    />
  )
}
