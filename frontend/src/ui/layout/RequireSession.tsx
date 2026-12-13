import type { ReactNode } from 'react'
import { Navigate } from 'react-router'
import { useSession } from '../../hooks/useSession'
import { Button } from '../design/Button'
import { AppSkeleton } from './AppSkeleton'
import { CenteredCard } from './CenteredCard'

/** Shows its content only to a signed-in person; everyone else goes to the login page. */
export function RequireSession({ children }: { children: ReactNode }) {
  const session = useSession()
  if (session.status === 'signed-in') return children
  if (session.status === 'signed-out') return <Navigate to="/login" replace />
  // Checking: most people who reach these screens are signed in, so show the app's own
  // frame loading, not the login page's look.
  if (session.status === 'checking') return <AppSkeleton />
  return (
    <CenteredCard>
      <p className="mb-5 text-fg-muted">Jotabot is not reachable right now.</p>
      <Button onClick={session.retry}>Try again</Button>
    </CenteredCard>
  )
}
