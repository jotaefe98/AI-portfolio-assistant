import * as Dialog from '@radix-ui/react-dialog'
import { NavLink, useNavigate } from 'react-router'
import { useChats } from '../../hooks/useChats'
import { useSession } from '../../hooks/useSession'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { Wordmark } from '../design/Wordmark'

interface MenuDrawerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

/**
 * The one menu, on every screen size: New chat on top, every past chat in a scrolling
 * list, and the account (which opens Settings) pinned at the bottom.
 */
export function MenuDrawer({ open, onOpenChange }: MenuDrawerProps) {
  const navigate = useNavigate()
  const chats = useChats()
  const session = useSession()
  const me = session.status === 'signed-in' ? session.me : null
  const close = () => onOpenChange(false)

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="animate-fade-in fixed inset-0 z-40 bg-ink-950/50 backdrop-blur-md" />
        <Dialog.Content
          aria-describedby={undefined}
          className="animate-drawer-in fixed inset-y-0 left-0 z-50 flex w-[min(20rem,85vw)] flex-col bg-ink-900 ring-1 ring-line/70 outline-none"
        >
          <div className="flex items-center justify-between px-4 pt-safe pb-2 md:pt-5">
            <Dialog.Title asChild>
              <span>
                <Wordmark />
                <span className="sr-only"> menu</span>
              </span>
            </Dialog.Title>
            <Dialog.Close
              aria-label="Close menu"
              className="grid size-10 place-items-center rounded-full text-fg-muted hover:bg-ink-800 hover:text-fg"
            >
              <Icon name="close" />
            </Dialog.Close>
          </div>

          <nav aria-label="Menu" className="flex min-h-0 flex-1 flex-col">
            <div className="px-3 py-2">
              <button
                type="button"
                onClick={() => {
                  close()
                  navigate('/')
                }}
                className="flex w-full items-center gap-3 rounded-2xl px-3 py-2.5 font-medium transition-colors hover:bg-ink-800"
              >
                <span className="bg-action grid size-7 place-items-center rounded-full text-white">
                  <Icon name="plus" className="size-4" />
                </span>
                New chat
              </button>
            </div>

            <h2 id="recents" className="px-6 pt-4 pb-2 text-xs font-medium tracking-wide text-fg-subtle uppercase">
              Recents
            </h2>
            <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 pb-3">
              {chats.status === 'loading' && (
                <div className="mx-3 mt-1 h-24 animate-pulse rounded-2xl bg-ink-850" />
              )}
              {chats.status === 'error' && (
                <button type="button" onClick={chats.retry} className="px-3 py-2 text-sm text-action-strong">
                  Load chats again
                </button>
              )}
              {chats.status === 'ready' && chats.chats.length === 0 && (
                <p className="px-3 py-2 text-sm text-fg-subtle">Your conversations will appear here.</p>
              )}
              {chats.status === 'ready' && chats.chats.length > 0 && (
                <ul aria-labelledby="recents" className="flex flex-col gap-0.5">
                  {chats.chats.map((chat) => (
                    <li key={chat.id}>
                      <NavLink
                        to={`/chat/${chat.id}`}
                        onClick={close}
                        className={({ isActive }) =>
                          cx(
                            'block truncate rounded-xl px-3 py-2.5 text-[0.95rem] transition-colors',
                            isActive ? 'bg-ink-800 text-fg' : 'text-fg-muted hover:bg-ink-850 hover:text-fg',
                          )
                        }
                      >
                        {chat.title}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="border-t border-line/70 px-3 pt-2 pb-safe md:pb-4">
              <NavLink
                to="/settings"
                onClick={close}
                aria-label="Settings"
                className={({ isActive }) =>
                  cx(
                    'flex items-center gap-3 rounded-2xl px-3 py-2.5 transition-colors hover:bg-ink-800',
                    isActive && 'bg-ink-800',
                  )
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
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
