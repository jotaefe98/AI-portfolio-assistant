import { motion } from 'motion/react'
import { useState } from 'react'
import type { Answer } from '../../domain/conversation'
import { kindLabel, sourceLabel, uniqueSources } from '../../domain/sources'
import { splitLinks } from '../../domain/links'
import type { MessageView } from '../../hooks/useConversation'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import type { OpenSource } from '../layout/shell'
import { useReveal } from './useReveal'

const appear = {
  initial: { opacity: 0, y: 8 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.25, ease: [0.22, 1, 0.36, 1] as const },
}

export function QuestionBubble({ message }: { message: MessageView }) {
  return (
    <motion.div {...appear} className="flex flex-col items-end gap-1">
      <p
        className={cx(
          'bg-brand-gradient max-w-[85%] rounded-bubble rounded-br-md px-4 py-3 whitespace-pre-wrap text-white shadow-lg shadow-violet/20',
          message.delivery === 'sending' && 'opacity-80',
          message.delivery === 'failed' && 'opacity-50',
        )}
      >
        {message.text}
      </p>
      {message.delivery === 'failed' && <span className="text-xs text-danger">Not sent</span>}
    </motion.div>
  )
}

interface AnswerBubbleProps {
  answer: Answer
  onOpenSource: (open: OpenSource) => void
  /** A just-arrived answer: write it out quickly, as if streamed. */
  reveal?: boolean
  onGrow?: () => void
}

export function AnswerBubble({ answer, onOpenSource, reveal = false, onGrow }: AnswerBubbleProps) {
  const [copied, setCopied] = useState(false)
  const shown = useReveal(answer.text, reveal, onGrow)
  const writing = shown < answer.text.length
  const sources = uniqueSources(answer.sources)
  // The tick shows only once the text is really copied (browsers refuse the clipboard on
  // plain-HTTP addresses, and the user can deny it).
  const copy = async () => {
    try {
      if (!navigator.clipboard) return
      await navigator.clipboard.writeText(answer.text)
    } catch {
      return
    }
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <motion.article {...appear} className="flex max-w-[92%] flex-col gap-2 md:max-w-[85%]">
      <div
        className={cx(
          'rounded-bubble rounded-bl-md px-4 py-3 ring-1 backdrop-blur-md',
          answer.answered ? 'bg-ink-850/90 ring-line/70' : 'bg-ink-900/85 text-fg-muted ring-line/40',
        )}
      >
        {!answer.answered && (
          <p className="mb-1 text-xs font-medium tracking-wide text-fg-subtle uppercase">
            Not in the documents
          </p>
        )}
        {writing ? (
          <>
            {/* Screen readers get the whole answer once, not every step of the writing. */}
            <p className="sr-only">{answer.text}</p>
            <p aria-hidden="true" className="leading-relaxed whitespace-pre-wrap">
              {answer.text.slice(0, shown)}
              <span className="ml-0.5 inline-block h-4 w-1.5 translate-y-0.5 animate-pulse rounded-sm bg-fg-muted" />
            </p>
          </>
        ) : (
        <p className="leading-relaxed whitespace-pre-wrap">
          {splitLinks(answer.text).map((part, index) =>
            part.kind === 'link' ? (
              <a
                key={index}
                href={part.href}
                target="_blank"
                rel="noopener noreferrer"
                className="break-all text-periwinkle underline underline-offset-2 hover:text-fg"
              >
                {part.href}
              </a>
            ) : (
              part.text
            ),
          )}
        </p>
        )}
      </div>
      {/* Sources and actions come in once the answer is written. */}
      <div className={cx('flex flex-wrap items-center gap-2 pl-1', writing ? 'invisible' : 'animate-fade-in')}>
        {sources.map((numbered) => {
          const { source, number } = numbered
          const kind = kindLabel(source.kind)
          const label = sourceLabel(source)
          return (
            <button
              key={source.chunkId}
              type="button"
              onClick={() => onOpenSource({ current: numbered, all: sources })}
              className="inline-flex max-w-full items-center gap-1.5 rounded-full bg-ink-950/65 py-1 pr-3 pl-1 text-xs text-fg-muted ring-1 ring-fg-subtle/50 backdrop-blur-md transition-colors hover:bg-ink-800 hover:text-fg"
              aria-label={`Source ${number}: ${label}`}
              title={source.documentTitle}
            >
              <span className="grid size-5 shrink-0 place-items-center rounded-full bg-ink-700 text-[0.7rem] font-semibold text-fg">
                {number}
              </span>
              {kind && <span className="shrink-0 text-fg-subtle">{kind} ·</span>}
              <span className="max-w-52 truncate">{label}</span>
            </button>
          )
        })}
        {answer.answered && answer.confidence === 'low' && (
          <span className="rounded-full bg-warn/10 px-2.5 py-1 text-xs text-warn">Low confidence</span>
        )}
        <button
          type="button"
          onClick={() => void copy()}
          aria-label={copied ? 'Copied' : 'Copy answer'}
          className="grid size-8 place-items-center rounded-full text-fg-subtle transition-colors hover:bg-ink-800 hover:text-fg"
        >
          <Icon name={copied ? 'check' : 'copy'} className="size-4" />
        </button>
      </div>
    </motion.article>
  )
}
