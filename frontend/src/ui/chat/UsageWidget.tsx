import * as Popover from '@radix-ui/react-popover'
import { Link } from 'react-router'
import { asPercent, mostUsed, share, timeUntil, type Usage } from '../../domain/usage'
import { useNow } from '../../hooks/useNow'
import { useUsage } from '../../hooks/useUsage'
import { cx } from '../design/cx'

const RADIUS = 8
const CIRCUMFERENCE = 2 * Math.PI * RADIUS

/** A ring that fills as the fullest limit does. */
function Ring({ part }: { part: number }) {
  return (
    <svg viewBox="0 0 22 22" className="size-[1.4rem] -rotate-90" aria-hidden>
      <circle cx="11" cy="11" r={RADIUS} fill="none" strokeWidth="3" className="stroke-ink-700" />
      {part > 0 && (
        <circle
          cx="11"
          cy="11"
          r={RADIUS}
          fill="none"
          strokeWidth="3"
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={CIRCUMFERENCE * (1 - part)}
          className={cx('transition-[stroke-dashoffset] duration-500', part >= 1 ? 'stroke-warn' : 'stroke-action')}
        />
      )}
    </svg>
  )
}

function Row({
  label,
  resets,
  part,
  amount = asPercent(part),
}: {
  label: string
  resets: string
  part: number
  /** How much is used, as shown: a percentage unless given (such as "1/5"). */
  amount?: string
}) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-baseline justify-between gap-4 text-sm">
        <span className="truncate text-fg">{label}</span>
        <span className="shrink-0 whitespace-nowrap text-fg-subtle tabular-nums">
          {resets}
          <span className="ml-3">{amount}</span>
        </span>
      </div>
      <div
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(part * 100)}
        className="h-1.5 overflow-hidden rounded-full bg-ink-700"
      >
        <div
          className={cx('h-full rounded-full', part >= 1 ? 'bg-warn' : 'bg-action')}
          style={{ width: `${part * 100}%` }}
        />
      </div>
    </div>
  )
}

function Details({ usage }: { usage: Usage }) {
  const now = useNow()
  const daily = `Resets in ${timeUntil(usage.resetsAt, now)}`
  return (
    <div className="flex flex-col gap-4">
      <Row
        label="Questions today"
        resets={daily}
        part={share(usage.questionsToday, usage.questionsPerDay)}
      />
      {/* Cost is left to Settings: questions are what a person counts in. */}
      <Row
        label="Per minute"
        resets="Resets every minute"
        part={share(usage.questionsLastMinute, usage.questionsPerMinute)}
        amount={`${usage.questionsLastMinute}/${usage.questionsPerMinute}`}
      />
    </div>
  )
}

/**
 * The person's usage at a glance, beside the send button: a ring for the fullest limit,
 * and on click the question limits with when they reset. Settings has the full numbers.
 */
export function UsageWidget() {
  const view = useUsage()
  if (view.status !== 'ready') return null
  const part = mostUsed(view.usage)

  return (
    <Popover.Root
      onOpenChange={(open) => {
        if (open) view.refresh()
      }}
    >
      <Popover.Trigger
        aria-label={`Usage limits: ${asPercent(part)} used`}
        className="grid size-10 shrink-0 place-items-center rounded-full transition-colors hover:bg-ink-800 data-[state=open]:bg-ink-800"
      >
        <Ring part={part} />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          side="top"
          align="end"
          sideOffset={10}
          collisionPadding={12}
          className="z-50 flex w-[24rem] max-w-[calc(100vw-1.5rem)] flex-col gap-4 rounded-2xl bg-ink-850 p-5 shadow-2xl ring-1 shadow-black/40 ring-line outline-none"
        >
          <div className="flex items-baseline justify-between gap-4">
            <h2 className="text-sm text-fg-subtle">Usage limits</h2>
            <Popover.Close asChild>
              <Link to="/settings" className="text-sm font-medium text-fg hover:text-action-strong">
                See all →
              </Link>
            </Popover.Close>
          </div>
          <Details usage={view.usage} />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  )
}
