import { useEffect, useRef } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router'
import { useConversation } from '../../hooks/useConversation'
import { Banner } from '../design/Banner'
import { Button } from '../design/Button'
import { ThinkingDots } from '../design/ThinkingDots'
import { Wordmark } from '../design/Wordmark'
import { Composer } from '../chat/Composer'
import { MessageList } from '../chat/MessageList'
import { SuggestedQuestions } from '../chat/SuggestedQuestions'

/** Carried when a new chat gets its id, so the same screen stays on (no re-mount). */
interface ChatLocationState {
  question?: string
  screenKey?: string
}

/**
 * `/chat` starts a new chat; `/chat/:chatId` continues one. Each new chat gets a fresh
 * screen, so "New chat" from inside a chat really starts over.
 */
export function ChatRoute() {
  const { chatId } = useParams()
  const location = useLocation()
  const state = location.state as ChatLocationState | null
  return <ChatScreen key={state?.screenKey ?? chatId ?? location.key} chatId={chatId} />
}

function ChatScreen({ chatId }: { chatId: string | undefined }) {
  const navigate = useNavigate()
  const location = useLocation()
  const state = location.state as ChatLocationState | null
  const screenKey = state?.screenKey ?? location.key
  const chat = useConversation(chatId, {
    onChatStarted: (id) => navigate(`/chat/${id}`, { replace: true, state: { screenKey } }),
  })

  // A suggested question picked on Home arrives with the navigation: ask it once.
  const suggested = state?.question
  const askedSuggestion = useRef(false)
  const { ask, status } = chat
  useEffect(() => {
    if (suggested && status === 'new' && !askedSuggestion.current) {
      askedSuggestion.current = true
      ask(suggested)
    }
  }, [suggested, status, ask])

  const empty = chat.status === 'new' && chat.messages.length === 0 && !chat.thinking

  return (
    <div className="bg-chat-backdrop flex h-dvh flex-col">
      <header className="flex items-center gap-2 border-b border-line/40 px-3 pt-safe pb-3 md:px-6 md:pt-5">
        <Button variant="ghost" icon="back" aria-label="Back to Home" className="md:hidden" onClick={() => navigate('/')} />
        <Wordmark compact />
        <h1 className="min-w-0 flex-1 truncate font-medium">{chat.title ?? 'New chat'}</h1>
      </header>

      <div className="flex-1 overflow-y-auto">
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
                Back to Home
              </Link>
            </div>
          )}
          {chat.status === 'error' && (
            <Banner tone="error" action={<Button variant="secondary" onClick={chat.reload}>Try again</Button>}>
              The conversation could not be loaded.
            </Banner>
          )}
          {empty && (
            <div className="flex flex-col gap-6 pt-[12dvh]">
              <h2 className="text-3xl font-semibold tracking-tight">What would you like to know?</h2>
              <SuggestedQuestions onPick={chat.ask} />
            </div>
          )}
          {(chat.status === 'ready' || chat.status === 'new') && (
            <MessageList messages={chat.messages} thinking={chat.thinking} />
          )}
        </div>
      </div>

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
        {chat.status !== 'not-found' && <Composer onSend={chat.ask} disabled={chat.thinking} />}
      </div>
    </div>
  )
}
