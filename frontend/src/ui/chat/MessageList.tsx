import { useEffect, useRef } from 'react'
import type { MessageView } from '../../hooks/useConversation'
import { ThinkingDots } from '../design/ThinkingDots'
import { useShell } from '../layout/shell'
import { AnswerBubble, QuestionBubble } from './Bubbles'

interface MessageListProps {
  messages: MessageView[]
  thinking: boolean
}

/** The conversation. New answers are announced to screen readers (role "log"). */
export function MessageList({ messages, thinking }: MessageListProps) {
  const shell = useShell()
  const end = useRef<HTMLDivElement>(null)

  useEffect(() => {
    end.current?.scrollIntoView?.({ behavior: 'smooth', block: 'end' })
  }, [messages.length, thinking])

  // While an answer is written out it grows: keep its end in view.
  const keepInView = () => end.current?.scrollIntoView?.({ block: 'end' })

  return (
    <div role="log" aria-label="Conversation" className="flex flex-col gap-5">
      {messages.map((message, index) =>
        message.role === 'user' ? (
          <QuestionBubble key={index} message={message} />
        ) : (
          <AnswerBubble
            key={index}
            answer={message}
            reveal={message.fresh}
            onGrow={keepInView}
            onOpenSource={(open) => shell?.showSource(open)}
          />
        ),
      )}
      {thinking && (
        <div className="w-fit rounded-bubble rounded-bl-md bg-ink-850/90 px-4 py-2.5 ring-1 ring-line/70">
          <ThinkingDots />
        </div>
      )}
      <div ref={end} />
    </div>
  )
}
