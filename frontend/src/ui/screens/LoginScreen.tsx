import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { firstName, tokenFromFragment, type Welcome } from '../../domain/session'
import { useLogin } from '../../hooks/useLogin'
import { useSession } from '../../hooks/useSession'
import { useWelcome } from '../../hooks/useWelcome'
import { Button } from '../design/Button'
import { Icon } from '../design/Icon'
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
  const welcome = useWelcome()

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
          <PrivateAccess />
          <h1 className="mt-4 text-xl font-semibold tracking-tight">This link no longer works</h1>
          <p className="mt-3 text-[0.95rem] leading-relaxed text-fg-muted">
            Login links expire after a week.{' '}
            {welcome ? `Ask ${firstName(welcome.candidate)} for a new one.` : 'Ask for a new one.'}
          </p>
          <Contact welcome={welcome} prompt="Need a new link?" />
        </>
      )}
      {login.status === 'no-link' && session.status !== 'checking' && (
        <>
          <PrivateAccess />
          <h1 className="mt-4 text-xl font-semibold tracking-tight">
            {welcome ? `${welcome.candidate}’s portfolio assistant` : 'Jotabot'}
          </h1>
          <p className="mt-3 text-[0.95rem] leading-relaxed text-fg-muted">
            Access is private. To sign in, open the personal link you were sent.
          </p>
          <Contact welcome={welcome} prompt="Don’t have a link?" />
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

function PrivateAccess() {
  return (
    <p className="inline-flex items-center gap-1.5 rounded-full bg-white/5 px-3 py-1 text-xs font-medium tracking-wide text-fg-muted uppercase ring-1 ring-white/10">
      <Icon name="lock" className="size-3.5" />
      Private access
    </p>
  )
}

/** Where to ask for access: the candidate's public profile, if one is configured. */
function Contact({ welcome, prompt }: { welcome: Welcome | null; prompt: string }) {
  if (!welcome?.contactUrl) return null
  const onLinkedIn = /(^|\.)linkedin\.com$/.test(new URL(welcome.contactUrl).hostname)
  return (
    <div className="mt-7 border-t border-white/10 pt-6">
      <p className="text-sm text-fg-subtle">{prompt}</p>
      <a
        href={welcome.contactUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-3 inline-flex h-11 items-center justify-center gap-2 rounded-full bg-white/[0.06] px-5 text-sm font-medium text-fg ring-1 ring-white/15 transition-colors hover:bg-white/10"
      >
        {onLinkedIn && <Icon name="linkedin" className="size-[1.1rem]" />}
        Contact {firstName(welcome.candidate)}
        {onLinkedIn && ' on LinkedIn'}
        <Icon name="external" className="size-3.5 text-fg-subtle" />
      </a>
    </div>
  )
}
