import { cx } from './cx'
import { Icon } from './Icon'

/** Jotabot's identity: a gradient mark and the name. There are no profile pictures. */
export function Wordmark({ compact = false, className }: { compact?: boolean; className?: string }) {
  return (
    <span className={cx('inline-flex items-center gap-2.5', className)}>
      <span className="bg-brand-gradient grid size-9 place-items-center rounded-xl text-white shadow-lg shadow-violet/30">
        <Icon name="sparkle" className="size-5" />
      </span>
      {!compact && <span className="text-lg font-semibold tracking-tight">Jotabot</span>}
    </span>
  )
}
