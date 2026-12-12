import type { ReactNode } from 'react'
import { Navigate } from 'react-router'
import { useSession } from '../../hooks/useSession'
import { Button } from '../design/Button'
import { ThinkingDots } from '../design/ThinkingDots'
import { CenteredCard } from './CenteredCard'

/** Shows its content only to a signed-in person; everyone else goes to the login page. */
export function RequireSession({ children }: { children: ReactNode }) {
  const session = useSession()
  if (session.status === 'signed-in') return children
  if (session.status === 'signed-out') return <Navigate to="/login" replace />
  return (
    <CenteredCard>
      {session.status === 'checking' ? (
        <ThinkingDots label="Loading" />
      ) : (
        <>
          <p className="mb-5 text-fg-muted">Jotabot is not reachable right now.</p>
          <Button onClick={session.retry}>Try again</Button>
        </>
      )}
    </CenteredCard>
  )
}
