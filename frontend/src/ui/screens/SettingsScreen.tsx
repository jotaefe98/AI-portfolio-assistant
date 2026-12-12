import type { ReactNode } from 'react'
import { useLogOut, useSession } from '../../hooks/useSession'
import { Button } from '../design/Button'
import { Card } from '../design/Card'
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
