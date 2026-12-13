import { useState, type FormEvent, type KeyboardEvent, type ReactNode } from 'react'
import { COUNTER_FROM_CHARS, MAX_QUESTION_CHARS, REMEMBERED_MESSAGES, canSend } from '../../domain/conversation'
import { BorderLight } from '../design/BorderLight'
import { numberToken } from '../design/timeToken'
import { useGlint } from '../design/useGlint'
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
  // While the box waits unfocused, a light runs around its border, on the shared glint
  // clock (so it flashes with the other glints); each new lap replays it. Focusing the box
  // stops it; clicking away rejoins the clock's rhythm, still in step with the others.
  const [focused, setFocused] = useState(false)
  const lap = useGlint(numberToken('--border-light-every-beats', 3), focused)
  // The lap seen when the box was last focused: only a newer one shows, so clicking away
  // does not replay an old lap at once.
  const [lapAtFocus, setLapAtFocus] = useState(0)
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
        {lap > lapAtFocus && !focused && <BorderLight key={lap} radius={28} />}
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
            setLapAtFocus(lap)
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
