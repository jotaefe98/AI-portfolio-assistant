import { useState, type FormEvent, type KeyboardEvent } from 'react'
import { COUNTER_FROM_CHARS, MAX_QUESTION_CHARS, canSend } from '../../domain/conversation'
import { BorderLight } from '../design/BorderLight'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'

interface ComposerProps {
  onSend: (question: string) => void
  disabled?: boolean
}

/** The question box, pinned at the bottom. Enter sends; Shift+Enter adds a line. */
export function Composer({ onSend, disabled = false }: ComposerProps) {
  const [text, setText] = useState('')
  // Each change replays the light that runs once around the border.
  const [lap, setLap] = useState(0)
  const runLap = () => setLap((n) => n + 1)
  const sendable = canSend(text) && !disabled

  const send = (event?: FormEvent) => {
    event?.preventDefault()
    if (!sendable) return
    onSend(text)
    setText('')
    runLap()
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) send(event)
  }

  return (
    <form onSubmit={send} className="flex flex-col gap-2">
      <div className="relative flex items-end gap-2 rounded-[1.75rem] bg-ink-900/85 p-2 pl-5 ring-1 ring-line backdrop-blur-xl focus-within:ring-action/60">
        {lap > 0 && <BorderLight key={lap} radius={28} />}
        <label htmlFor="question" className="sr-only">
          Your question
        </label>
        <textarea
          id="question"
          rows={1}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
          onFocus={runLap}
          enterKeyHint="send"
          placeholder="Ask about the candidate…"
          className="field-sizing-content max-h-40 min-h-10 flex-1 resize-none bg-transparent py-2.5 leading-snug outline-none placeholder:text-fg-subtle"
        />
        <button
          type="submit"
          disabled={!sendable}
          aria-label="Send"
          className="bg-action hover:bg-action-strong grid size-10 shrink-0 place-items-center rounded-full text-white transition-colors disabled:bg-ink-700 disabled:text-fg-subtle"
        >
          <Icon name="send" />
        </button>
      </div>
      <div className="relative px-12 text-center text-xs text-fg-subtle">
        <p>Answers come only from the candidate&apos;s documents, always with sources.</p>
        {text.length >= COUNTER_FROM_CHARS && (
          <p className={cx('absolute top-0 right-3 tabular-nums', text.length > MAX_QUESTION_CHARS && 'text-danger')}>
            {MAX_QUESTION_CHARS - text.length}
          </p>
        )}
      </div>
    </form>
  )
}
