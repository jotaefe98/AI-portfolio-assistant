import type { ReactNode } from 'react'
import { cx } from './cx'
import { Icon } from './Icon'

interface BannerProps {
  tone?: 'info' | 'warning' | 'error'
  children: ReactNode
  action?: ReactNode
}

const TONES = {
  info: 'bg-ink-800 text-fg ring-line',
  warning: 'bg-warn/10 text-warn ring-warn/30',
  error: 'bg-danger/10 text-danger ring-danger/30',
}

/** A calm, inline message. Announced to screen readers when it appears. */
export function Banner({ tone = 'info', children, action }: BannerProps) {
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={cx('flex items-center gap-3 rounded-2xl px-4 py-3 text-sm ring-1', TONES[tone])}
    >
      <Icon name="alert" className="size-5 shrink-0" />
      <p className="flex-1">{children}</p>
      {action}
    </div>
  )
}
