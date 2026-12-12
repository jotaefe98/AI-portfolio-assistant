import type { ReactNode } from 'react'
import { formatUsd, share, type Usage } from '../../domain/usage'
import { useLogOut, useSession } from '../../hooks/useSession'
import { useUsage } from '../../hooks/useUsage'
import { Button } from '../design/Button'
import { Card } from '../design/Card'
import { cx } from '../design/cx'
import { Page } from '../layout/Page'

const REPOSITORY_URL = 'https://github.com/jotaefe98/AI-portfolio-assistant'

function Section({ title, children }: { title: string; children: ReactNode }) {
  const id = `settings-${title.toLowerCase().replace(/\W+/g, '-')}`
  return (
    <section aria-labelledby={id} className="flex flex-col gap-3">
      <h2 id={id} className="text-sm font-medium text-fg-muted">
        {title}
      </h2>
      <Card className="text-[0.95rem] leading-relaxed">{children}</Card>
    </section>
  )
}

function Meter({ label, used, limit, shown }: { label: string; used: number; limit: number; shown: string }) {
  const full = share(used, limit)
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-baseline justify-between gap-4">
        <span className="text-fg-subtle">{label}</span>
        <span className="tabular-nums">{shown}</span>
      </div>
      <div
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={limit}
        aria-valuenow={Math.min(used, limit)}
        aria-valuetext={shown}
        className="h-1.5 overflow-hidden rounded-full bg-ink-800"
      >
        <div
          className={cx('h-full rounded-full', full >= 1 ? 'bg-warn' : 'bg-action')}
          style={{ width: `${full * 100}%` }}
        />
      </div>
    </div>
  )
}

function UsageDetails({ usage }: { usage: Usage }) {
  const resets = usage.resetsAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  return (
    <div className="flex flex-col gap-4">
      <Meter
        label="Questions today"
        used={usage.questionsToday}
        limit={usage.questionsPerDay}
        shown={`${usage.questionsToday} of ${usage.questionsPerDay}`}
      />
      <Meter
        label="Questions this minute"
        used={usage.questionsLastMinute}
        limit={usage.questionsPerMinute}
        shown={`${usage.questionsLastMinute} of ${usage.questionsPerMinute}`}
      />
      <Meter
        label="Cost of your answers today"
        used={usage.spendTodayUsd}
        limit={usage.dailySpendLimitUsd}
        shown={`${formatUsd(usage.spendTodayUsd)} of ${formatUsd(usage.dailySpendLimitUsd)}`}
      />
      <p className="text-sm text-fg-subtle">
        Limits are checked before every question, so no model call is made once one is reached.
        Daily counts start again at {resets}.
      </p>
    </div>
  )
}

function UsageSection() {
  const view = useUsage()
  return (
    <Section title="Usage and limits">
      {view.status === 'loading' && <p className="text-fg-subtle">Loading…</p>}
      {view.status === 'error' && (
        <p className="text-fg-subtle">
          Usage could not be loaded.{' '}
          <button type="button" onClick={view.retry} className="text-action-strong hover:underline">
            Try again
          </button>
        </p>
      )}
      {view.status === 'ready' && <UsageDetails usage={view.usage} />}
    </Section>
  )
}

export function SettingsScreen() {
  const session = useSession()
  const { logOut, pending } = useLogOut()
  const me = session.status === 'signed-in' ? session.me : null

  return (
    <Page title="Settings">
      <div className="flex flex-col gap-8 pb-10">
        <Section title="Account">
          <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
            <dt className="text-fg-subtle">Name</dt>
            <dd>{me?.name ?? '…'}</dd>
            <dt className="text-fg-subtle">Company</dt>
            <dd>{me?.company ?? '…'}</dd>
          </dl>
          <p className="mt-3 text-sm text-fg-subtle">
            Access is by invitation, so these details are set by the candidate.
          </p>
        </Section>

        <UsageSection />

        <Section title="How Jotabot is built">
          <p>
            Jotabot is part of the portfolio: the way it is built is meant to be read. Every
            answer is drawn only from the candidate&apos;s documents and cites them. Each
            company&apos;s material is kept apart, and every model call is metered and capped.
          </p>
          <a
            href={REPOSITORY_URL}
            target="_blank"
            rel="noreferrer"
            className="mt-3 inline-block text-action-strong hover:underline"
          >
            Read the code and the design decisions
          </a>
        </Section>

        <Section title="What is stored, and why">
          <ul className="flex list-disc flex-col gap-2 pl-5">
            <li>Your name, email and company: to let you in and tailor answers to the role.</li>
            <li>Your chats and their sources: so you can come back to them.</li>
            <li>The size and cost of each answer: to enforce the usage limits.</li>
            <li>A sign-in session for 30 days, kept in a cookie that scripts cannot read.</li>
          </ul>
          <p className="mt-3 text-sm text-fg-subtle">
            The candidate may also keep a short note about your company and role, used only
            to tailor answers.
          </p>
        </Section>

        <Button variant="secondary" icon="logout" onClick={logOut} disabled={pending} className="self-start">
          Log out
        </Button>
      </div>
    </Page>
  )
}
