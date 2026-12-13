import { useEffect, useState, type FormEvent, type KeyboardEvent, type ReactNode } from 'react'
import { COUNTER_FROM_CHARS, MAX_QUESTION_CHARS, REMEMBERED_MESSAGES, canSend } from '../../domain/conversation'
import { BorderLight } from '../design/BorderLight'
import { timeToken } from '../design/timeToken'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'

interface ComposerProps {
  onSend: (question: string) => void
  disabled?: boolean
  /** Shown beside the send button, such as the usage ring. */
  accessory?: ReactNode
}

/** The question box, pinned at the bottom. Enter sends; Shift+Enter adds a line. */
export function Composer({ onSend, disabled = false, accessory }: ComposerProps) {
  const [text, setText] = useState('')
  // While the box waits unfocused, a light runs around its border: first after a short
  // delay, then now and then; each change of `lap` replays it. Focusing the box stops it
  // and clears the last lap, so clicking away starts the count again from zero.
  const [lap, setLap] = useState(0)
  const [focused, setFocused] = useState(false)
  useEffect(() => {
    if (focused) return
    const delay = timeToken('--border-light-delay', 5000)
    const every = timeToken('--border-light-interval', 15000)
    const next = () => setLap((n) => n + 1)
    let repeat: ReturnType<typeof setInterval> | undefined
    const first = setTimeout(() => {
      next()
      repeat = setInterval(next, every)
    }, delay)
    return () => {
      clearTimeout(first)
      clearInterval(repeat)
    }
  }, [focused])
  const sendable = canSend(text) && !disabled

  const send = (event?: FormEvent) => {
    event?.preventDefault()
    if (!sendable) return
    onSend(text)
    setText('')
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) send(event)
  }

  return (
    <form onSubmit={send} className="flex flex-col gap-2">
      <div className="relative flex items-end gap-2 rounded-[1.75rem] bg-ink-900/85 p-2 pl-5 ring-1 ring-line backdrop-blur-xl focus-within:ring-action/60">
        {lap > 0 && !focused && <BorderLight key={lap} radius={28} />}
        <label htmlFor="question" className="sr-only">
          Your question
        </label>
        <textarea
          id="question"
          rows={1}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
          onFocus={() => {
            setFocused(true)
            setLap(0)
          }}
          onBlur={() => setFocused(false)}
          enterKeyHint="send"
          placeholder="Ask about the candidate…"
          className="field-sizing-content max-h-40 min-h-10 flex-1 resize-none bg-transparent py-2.5 leading-snug outline-none placeholder:text-fg-subtle"
        />
        {accessory}
        <button
          type="submit"
          disabled={!sendable}
          aria-label="Send"
          className="bg-action hover:bg-action-strong grid size-10 shrink-0 place-items-center rounded-full text-white transition-colors disabled:bg-ink-700 disabled:text-fg-subtle"
        >
          <Icon name="send" />
        </button>
      </div>
      <div className="text-legible relative px-8 text-center text-[0.65rem] text-fg-subtle md:px-12 md:text-xs">
        {/* Phones get one short line; wider screens have room for the full wording. */}
        <p className="truncate md:hidden">
          Sourced answers only · remembers the last {REMEMBERED_MESSAGES} messages
        </p>
        <p className="hidden md:block">Answers come only from the candidate&apos;s documents, always with sources.</p>
        <p className="hidden md:block">
          Jotabot remembers the last {REMEMBERED_MESSAGES} messages of each chat.
        </p>
        {text.length >= COUNTER_FROM_CHARS && (
          <p className={cx('absolute top-0 right-3 tabular-nums', text.length > MAX_QUESTION_CHARS && 'text-danger')}>
            {MAX_QUESTION_CHARS - text.length}
          </p>
        )}
      </div>
    </form>
  )
}
