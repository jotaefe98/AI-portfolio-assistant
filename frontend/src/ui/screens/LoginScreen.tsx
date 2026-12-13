import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { tokenFromFragment } from '../../domain/session'
import { useLogin } from '../../hooks/useLogin'
import { useSession } from '../../hooks/useSession'
import { Button } from '../design/Button'
import { ThinkingDots } from '../design/ThinkingDots'
import { CenteredCard } from '../layout/CenteredCard'

/** Where a login link lands: `/login#token=…`. */
export function LoginScreen() {
  const location = useLocation()
  const navigate = useNavigate()
  // Keep the token, then take it out of the address bar and the history at once. A link
  // opened while this page is already showing changes only the fragment, so watch it.
  const [token, setToken] = useState(() => tokenFromFragment(location.hash))
  const fragmentToken = tokenFromFragment(location.hash)
  if (fragmentToken && fragmentToken !== token) setToken(fragmentToken)
  useEffect(() => {
    if (location.hash) navigate({ pathname: location.pathname, hash: '' }, { replace: true })
  }, [location.hash, location.pathname, navigate])

  const login = useLogin(token)
  const session = useSession()

  if (login.status === 'signed-in') return <Navigate to="/" replace />
  // Already signed in on this device: an old or expired link still leads to the chat.
  if (login.status !== 'signing-in' && login.status !== 'unavailable' && session.status === 'signed-in') {
    return <Navigate to="/" replace />
  }

  return (
    <CenteredCard>
      {login.status === 'signing-in' && (
        <div className="flex flex-col items-center gap-3">
          <ThinkingDots label="Signing you in" />
          <p className="text-fg-muted">Signing you in…</p>
        </div>
      )}
      {login.status === 'invalid-link' && (
        <>
          <h1 className="text-lg font-semibold">This link no longer works</h1>
          <p className="mt-2 text-sm text-fg-muted">
            Login links expire after a week. Ask the person who sent it for a new one.
          </p>
        </>
      )}
      {login.status === 'no-link' && session.status !== 'checking' && (
        <>
          <h1 className="text-lg font-semibold">Jotabot is invitation-only</h1>
          <p className="mt-2 text-sm text-fg-muted">
            Open the link from your invitation to sign in.
          </p>
        </>
      )}
      {login.status === 'unavailable' && (
        <>
          <h1 className="text-lg font-semibold">Jotabot is not reachable</h1>
          <p className="mt-2 mb-5 text-sm text-fg-muted">Please check your connection and try again.</p>
          <Button onClick={login.retry}>Try again</Button>
        </>
      )}
    </CenteredCard>
  )
}
