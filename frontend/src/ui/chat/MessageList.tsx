import { useEffect, useRef, useState } from 'react'
import type { Source } from '../../domain/conversation'
import type { MessageView } from '../../hooks/useConversation'
import { ThinkingDots } from '../design/ThinkingDots'
import { AnswerBubble, QuestionBubble } from './Bubbles'
import { SourcePanel } from './SourcePanel'

interface MessageListProps {
  messages: MessageView[]
  thinking: boolean
}

/** The conversation. New answers are announced to screen readers (role "log"). */
export function MessageList({ messages, thinking }: MessageListProps) {
  const [open, setOpen] = useState<{ source: Source; number: number } | null>(null)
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
            onOpenSource={(source, number) => setOpen({ source, number })}
          />
        ),
      )}
      {thinking && (
        <div className="w-fit rounded-bubble rounded-bl-md bg-ink-850/90 px-4 py-2.5 ring-1 ring-line/70">
          <ThinkingDots />
        </div>
      )}
      <div ref={end} />
      <SourcePanel source={open?.source ?? null} number={open?.number ?? 0} onClose={() => setOpen(null)} />
    </div>
  )
}
