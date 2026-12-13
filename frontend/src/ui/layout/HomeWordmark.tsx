import { Wordmark } from '../design/Wordmark'
import { useNewChat } from './useNewChat'

/** Jotabot's name in the menu, which also opens a new chat. It has no hover look. */
export function HomeWordmark({ onNavigate }: { onNavigate?: () => void }) {
  const newChat = useNewChat()
  return (
    <button
      type="button"
      aria-label="Jotabot: new chat"
      onClick={() => {
        onNavigate?.()
        newChat()
      }}
      className="rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-action-strong"
    >
      <Wordmark />
    </button>
  )
}
