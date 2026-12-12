import { Link } from 'react-router'
import { timeAgo, type ChatSummary } from '../../domain/conversation'
import { Icon } from '../design/Icon'

export function ChatList({ chats, label }: { chats: ChatSummary[]; label: string }) {
  return (
    <ul aria-label={label} className="divide-y divide-line/60 overflow-hidden rounded-card bg-ink-850 ring-1 ring-line/70">
      {chats.map((chat) => (
        <li key={chat.id}>
          <Link
            to={`/chat/${chat.id}`}
            className="flex items-center gap-3 px-5 py-4 transition-colors hover:bg-ink-800"
          >
            <Icon name="chats" className="size-5 shrink-0 text-fg-subtle" />
            <span className="min-w-0 flex-1 truncate">{chat.title}</span>
            <span className="shrink-0 text-xs text-fg-subtle">{timeAgo(chat.updatedAt)}</span>
          </Link>
        </li>
      ))}
    </ul>
  )
}
