import { NavLink, useLocation, useNavigate } from 'react-router'
import { useChats, useDeleteChat } from '../../hooks/useChats'
import { useSession } from '../../hooks/useSession'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { ChatRow } from './ChatRow'
import { useNewChat } from './useNewChat'

interface MenuContentProps {
  label: string
  /** Runs after choosing anything, e.g. to close the phone menu. */
  onNavigate?: () => void
}

/**
 * The menu itself, shared by the phone drawer and the desktop sidebar: New chat on top,
 * every past chat in a scrolling list, and the account (which opens Settings) at the bottom.
 */
export function MenuContent({ label, onNavigate }: MenuContentProps) {
  const navigate = useNavigate()
  const chats = useChats()
  const deleteChat = useDeleteChat()
  const newChat = useNewChat()
  const location = useLocation()
  const session = useSession()
  const me = session.status === 'signed-in' ? session.me : null
  const recentsId = `${label.toLowerCase()}-recents`

  const remove = (id: string) => {
    // Leaving a deleted chat that is open: go to a new one.
    void deleteChat(id).then(
      () => {
        if (location.pathname === `/chat/${id}`) navigate('/', { replace: true })
      },
      () => undefined, // it stays in the list, which is reloaded from the API
    )
  }

  return (
    <nav aria-label={label} className="flex min-h-0 flex-1 flex-col">
      <div className="px-3 py-2">
        <button
          type="button"
          onClick={() => {
            onNavigate?.()
            newChat()
          }}
          className="flex w-full items-center gap-3 rounded-2xl px-3 py-2.5 font-medium transition-colors hover:bg-ink-800"
        >
          <span className="bg-action grid size-7 place-items-center rounded-full text-white">
            <Icon name="plus" className="size-4" />
          </span>
          New chat
        </button>
      </div>

      <h2 id={recentsId} className="px-6 pt-4 pb-2 text-xs font-medium tracking-wide text-fg-subtle uppercase">
        Recents
      </h2>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 pb-3">
        {chats.status === 'loading' && <div className="mx-3 mt-1 h-24 animate-pulse rounded-2xl bg-ink-850" />}
        {chats.status === 'error' && (
          <button type="button" onClick={chats.retry} className="px-3 py-2 text-sm text-action-strong">
            Load chats again
          </button>
        )}
        {chats.status === 'ready' && chats.chats.length === 0 && (
          <p className="px-3 py-2 text-sm text-fg-subtle">Your conversations will appear here.</p>
        )}
        {chats.status === 'ready' && chats.chats.length > 0 && (
          <ul aria-labelledby={recentsId} className="flex flex-col gap-0.5">
            {chats.chats.map((chat) => (
              <ChatRow key={chat.id} chat={chat} onOpen={onNavigate} onDelete={remove} />
            ))}
          </ul>
        )}
      </div>

      <div className="border-t border-line/70 px-3 pt-2 pb-safe md:pb-4">
        <NavLink
          to="/settings"
          onClick={onNavigate}
          aria-label="Settings"
          className={({ isActive }) =>
            cx('flex items-center gap-3 rounded-2xl px-3 py-2.5 transition-colors hover:bg-ink-800', isActive && 'bg-ink-800')
          }
        >
          <span
            aria-hidden
            className="bg-brand-gradient grid size-9 shrink-0 place-items-center rounded-full text-sm font-semibold text-white"
          >
            {me?.name.charAt(0).toUpperCase() ?? '·'}
          </span>
          <span aria-hidden className="min-w-0 flex-1">
            <span className="block truncate font-medium">{me?.name ?? '…'}</span>
            <span className="block truncate text-xs text-fg-subtle">{me?.company ?? ''}</span>
          </span>
          <Icon name="settings" className="size-5 shrink-0 text-fg-subtle" />
        </NavLink>
      </div>
    </nav>
  )
}
