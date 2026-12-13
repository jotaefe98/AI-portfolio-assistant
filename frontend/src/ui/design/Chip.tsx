import type { ButtonHTMLAttributes } from 'react'
import { cx } from './cx'

interface ChipProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  selected?: boolean
  /** compact: smaller on phones, the usual size from the md breakpoint up. */
  size?: 'regular' | 'compact'
}

const SIZES = {
  regular: 'min-h-10 px-4 py-2 text-sm',
  compact: 'min-h-8 px-3 py-1.5 text-xs md:min-h-10 md:px-4 md:py-2 md:text-sm',
}

/** An outlined pill, filled white when chosen. Used for suggested questions and sources. */
export function Chip({ selected = false, size = 'regular', className, type = 'button', ...props }: ChipProps) {
  return (
    <button
      type={type}
      aria-pressed={selected}
      className={cx(
        'inline-flex items-center gap-1.5 rounded-full text-left',
        SIZES[size],
        'transition-colors duration-150',
        selected
          ? 'bg-fg text-ink-950'
          : // A dark frosted fill keeps the text readable over the synthwave background.
            'bg-ink-950/65 text-fg ring-1 ring-fg-subtle/60 backdrop-blur-md hover:bg-ink-800 hover:ring-fg-muted',
        className,
      )}
      {...props}
    />
  )
}
