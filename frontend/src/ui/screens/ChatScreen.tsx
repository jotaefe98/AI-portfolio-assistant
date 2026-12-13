import { Link, useLocation, useNavigate, useParams } from 'react-router'
import { useConversation } from '../../hooks/useConversation'
import { useSession } from '../../hooks/useSession'
import { SynthwaveBackdrop } from '../backdrop/SynthwaveBackdrop'
import { SynthwaveToggle } from '../backdrop/SynthwaveToggle'
import { useSynthwave } from '../backdrop/useSynthwave'
import { Banner } from '../design/Banner'
import { Button } from '../design/Button'
import { Card } from '../design/Card'
import { ThinkingDots } from '../design/ThinkingDots'
import { Composer } from '../chat/Composer'
import { MessageList } from '../chat/MessageList'
import { SuggestedQuestions } from '../chat/SuggestedQuestions'
import { UsageWidget } from '../chat/UsageWidget'
import { TopBar } from '../layout/TopBar'

/** Carried when a new chat gets its id, so the same screen stays on (no re-mount). */
interface ChatLocationState {
  screenKey?: string
}

/**
 * `/` starts a new chat; `/chat/:chatId` continues one. Each new chat gets a fresh
 * screen, so "New chat" from inside a chat really starts over.
 */
export function ChatRoute() {
  const { chatId } = useParams()
  const location = useLocation()
  const state = location.state as ChatLocationState | null
  return <ChatScreen key={state?.screenKey ?? chatId ?? location.key} chatId={chatId} />
}

function Welcome({ onPick }: { onPick: (question: string) => void }) {
  const session = useSession()
  const me = session.status === 'signed-in' ? session.me : null
  return (
    <div className="flex flex-col gap-8 pt-2 md:pt-8">
      <Card tone="gradient" className="p-6 md:p-8">
        <p className="text-sm text-white/80">{me ? `Hi ${me.name}, from ${me.company}` : 'Welcome'}</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight md:text-3xl">
          Ask Jotabot about the candidate
        </h1>
        <p className="mt-2 max-w-prose text-sm text-white/85">
          Answers are based on the candidate&apos;s own documents, projects and LinkedIn, always
          with their sources.
        </p>
      </Card>
      <section aria-labelledby="suggested" className="flex flex-col gap-3">
        <h2 id="suggested" className="text-lg font-semibold tracking-tight">
          What would you like to know?
        </h2>
        <SuggestedQuestions onPick={onPick} />
      </section>
    </div>
  )
}

function ChatScreen({ chatId }: { chatId: string | undefined }) {
  const navigate = useNavigate()
  const location = useLocation()
  const state = location.state as ChatLocationState | null
  const screenKey = state?.screenKey ?? location.key
  const chat = useConversation(chatId, {
    onChatStarted: (id) => navigate(`/chat/${id}`, { replace: true, state: { screenKey } }),
  })

  const empty = chat.status === 'new' && chat.messages.length === 0 && !chat.thinking
  const [synthwave, toggleSynthwave] = useSynthwave()

  return (
    <div className="bg-chat-backdrop relative isolate flex h-dvh flex-col">
      {synthwave && <SynthwaveBackdrop />}
      <TopBar
        className="border-b border-line/40"
        end={<SynthwaveToggle on={synthwave} onToggle={toggleSynthwave} />}
      >
        {/* A new chat has no title yet: the welcome card says what this is. */}
        {!empty && <h1 className="truncate font-medium">{chat.title ?? 'New chat'}</h1>}
      </TopBar>

      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-4 py-6 md:px-8">
          {chat.status === 'loading' && (
            <div className="grid place-items-center py-20">
              <ThinkingDots label="Loading the conversation" />
            </div>
          )}
          {chat.status === 'not-found' && (
            <div className="py-16 text-center">
              <p className="text-lg font-medium">This conversation could not be found</p>
              <Link to="/" className="mt-3 inline-block text-action-strong hover:underline">
                Start a new chat
              </Link>
            </div>
          )}
          {chat.status === 'error' && (
            <Banner tone="error" action={<Button variant="secondary" onClick={chat.reload}>Try again</Button>}>
              The conversation could not be loaded.
            </Banner>
          )}
          {empty && <Welcome onPick={chat.ask} />}
          {(chat.status === 'ready' || chat.status === 'new') && (
            <MessageList messages={chat.messages} thinking={chat.thinking} />
          )}
        </div>
      </main>

      <div className="mx-auto w-full max-w-3xl px-3 pb-safe md:px-8 md:pb-6">
        {chat.problem && (
          <div className="mb-3">
            <Banner
              tone={chat.problem.kind === 'limit-reached' ? 'warning' : 'error'}
              action={
                chat.problem.kind === 'limit-reached' ? undefined : (
                  <Button variant="secondary" className="h-9 px-4" onClick={chat.retry}>
                    Try again
                  </Button>
                )
              }
            >
              {chat.problem.message}
            </Banner>
          </div>
        )}
        {chat.status !== 'not-found' && (
          <Composer onSend={chat.ask} disabled={chat.thinking} accessory={<UsageWidget />} />
        )}
      </div>
    </div>
  )
}
