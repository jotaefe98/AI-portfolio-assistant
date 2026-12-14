import * as DropdownMenu from '@radix-ui/react-dropdown-menu'
import { useRef, useState } from 'react'
import { NavLink } from 'react-router'
import type { ChatSummary } from '../../domain/conversation'
import { ConfirmDialog } from '../design/ConfirmDialog'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'

interface ChatRowProps {
  chat: ChatSummary
  onOpen?: () => void
  onDelete: (id: string) => void
}

/**
 * One past chat in the menu. Hovering highlights it and shows a "…" button (always shown
 * on touch screens, which cannot hover); its menu offers Delete. A mouse opens the menu on
 * press, as menus do; a finger only on a tap, so touching it while scrolling the list does
 * not open it (the browser sends no click once the finger moves). Delete asks first.
 */
export function ChatRow({ chat, onOpen, onDelete }: ChatRowProps) {
  const [menuOpen, setMenuOpen] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const touched = useRef(false)
  return (
    <li className="group relative">
      <NavLink
        to={`/chat/${chat.id}`}
        onClick={onOpen}
        className={({ isActive }) =>
          cx(
            'block rounded-xl py-2.5 pl-3 text-[0.95rem] transition-colors',
            // Room for the "…" button only while it shows, so the fade ends before it.
            menuOpen ? 'pr-11' : 'pr-3 group-hover:pr-11 [@media(hover:none)]:pr-11',
            isActive
              ? 'bg-ink-800 text-fg'
              : cx('text-fg-muted group-hover:bg-ink-850 group-hover:text-fg', menuOpen && 'bg-ink-850 text-fg'),
          )
        }
      >
        {/* A long title fades out instead of ending in "…", which the menu button uses. */}
        <span className="block overflow-hidden whitespace-nowrap [mask-image:linear-gradient(to_right,#000_calc(100%-2.5rem),transparent)]">
          {chat.title}
        </span>
      </NavLink>
      <DropdownMenu.Root open={menuOpen} onOpenChange={setMenuOpen} modal={false}>
        <DropdownMenu.Trigger
          aria-label={`Options for ${chat.title}`}
          onPointerDown={(event) => {
            // Stops the menu opening the moment a finger lands; the tap's click opens it.
            touched.current = event.pointerType !== 'mouse'
            if (touched.current) event.preventDefault()
          }}
          onClick={() => {
            if (touched.current) setMenuOpen((open) => !open)
            touched.current = false
          }}
          className={cx(
            'absolute top-1/2 right-1.5 grid size-8 -translate-y-1/2 place-items-center rounded-lg text-fg-muted',
            'transition-opacity hover:bg-ink-700 hover:text-fg focus-visible:opacity-100',
            '[@media(hover:none)]:opacity-100',
            menuOpen ? 'bg-ink-700 text-fg opacity-100' : 'opacity-0 group-hover:opacity-100',
          )}
        >
          <Icon name="more" className="size-5" />
        </DropdownMenu.Trigger>
        <DropdownMenu.Portal>
          <DropdownMenu.Content
            align="end"
            sideOffset={6}
            collisionPadding={8}
            className="z-50 min-w-44 rounded-2xl bg-ink-850 p-1.5 shadow-2xl ring-1 shadow-black/40 ring-line"
          >
            <DropdownMenu.Item
              onSelect={() => setConfirming(true)}
              className={cx(
                'flex cursor-pointer items-center justify-between gap-8 rounded-xl px-3 py-2 text-[0.95rem] text-danger',
                'outline-none data-[highlighted]:bg-danger/10',
              )}
            >
              Delete
              <Icon name="trash" className="size-[1.1rem]" />
            </DropdownMenu.Item>
          </DropdownMenu.Content>
        </DropdownMenu.Portal>
      </DropdownMenu.Root>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title="Delete chat?"
        confirmLabel="Delete"
        onConfirm={() => onDelete(chat.id)}
      >
        This chat will be deleted. This can’t be undone.
      </ConfirmDialog>
    </li>
  )
}
