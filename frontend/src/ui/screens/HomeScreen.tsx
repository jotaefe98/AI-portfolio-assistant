import { Link, useNavigate } from 'react-router'
import { useChats } from '../../hooks/useChats'
import { useSession } from '../../hooks/useSession'
import { Button } from '../design/Button'
import { Card } from '../design/Card'
import { Wordmark } from '../design/Wordmark'
import { ChatList } from '../chat/ChatList'
import { SuggestedQuestions } from '../chat/SuggestedQuestions'

const RECENT_CHATS = 4

export function HomeScreen() {
  const navigate = useNavigate()
  const session = useSession()
  const chats = useChats()
  const me = session.status === 'signed-in' ? session.me : null

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 px-5 pt-safe pb-8 md:px-8 md:pt-10">
      <header className="mt-4 md:hidden">
        <Wordmark />
      </header>

      <Card tone="gradient" className="p-6 md:p-8">
        <p className="text-sm text-white/80">{me ? `Hi ${me.name}, from ${me.company}` : 'Welcome'}</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight md:text-3xl">
          Ask Jotabot about the candidate
        </h1>
        <p className="mt-2 max-w-prose text-sm text-white/85">
          Career, projects and the decisions behind this assistant. Every answer comes from the
          candidate&apos;s own documents, with its sources.
        </p>
      </Card>

      <section aria-labelledby="suggested" className="flex flex-col gap-3">
        <h2 id="suggested" className="text-sm font-medium text-fg-muted">
          Start with a question
        </h2>
        <SuggestedQuestions onPick={(question) => navigate('/chat', { state: { question } })} />
      </section>

      <section aria-labelledby="recent" className="flex flex-col gap-3">
        <div className="flex items-baseline justify-between">
          <h2 id="recent" className="text-sm font-medium text-fg-muted">
            Recent chats
          </h2>
          {chats.status === 'ready' && chats.chats.length > RECENT_CHATS && (
            <Link to="/chats" className="text-sm text-action-strong hover:underline">
              See all
            </Link>
          )}
        </div>
        {chats.status === 'loading' && <div className="h-28 animate-pulse rounded-card bg-ink-850" />}
        {chats.status === 'error' && (
          <Button variant="secondary" onClick={chats.retry} className="self-start">
            Load chats again
          </Button>
        )}
        {chats.status === 'ready' &&
          (chats.chats.length > 0 ? (
            <ChatList label="Recent chats" chats={chats.chats.slice(0, RECENT_CHATS)} />
          ) : (
            <p className="text-sm text-fg-subtle">Your conversations will appear here.</p>
          ))}
      </section>
    </div>
  )
}
