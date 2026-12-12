import { useNavigate } from 'react-router'
import { Button } from '../design/Button'
import { Wordmark } from '../design/Wordmark'

export function ChatScreen() {
  const navigate = useNavigate()
  return (
    <div className="bg-chat-backdrop flex min-h-dvh flex-col md:min-h-0 md:flex-1">
      <header className="flex items-center gap-2 px-3 pt-safe md:px-6 md:pt-5">
        <Button variant="ghost" icon="back" aria-label="Back to Home" className="md:hidden" onClick={() => navigate('/')} />
        <Wordmark />
      </header>
      <div className="flex flex-1 items-center justify-center px-6 text-center text-fg-muted">
        Ask anything about the candidate&apos;s career and projects.
      </div>
    </div>
  )
}
