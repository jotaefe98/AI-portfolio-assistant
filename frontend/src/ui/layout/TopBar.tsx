import type { ReactNode } from 'react'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { useShell, type Shell } from './shell'

const iconButton =
  'grid size-11 shrink-0 place-items-center rounded-full text-fg-muted transition-colors hover:bg-ink-800 hover:text-fg'

/**
 * The bar at the top of every signed-in screen, with a line under it that stays in place
 * while the content below scrolls: on phones the menu button; on larger
 * screens the button that reopens a closed sidebar. Then the title, and any buttons at the
 * end (`end`).
 */
export function TopBar({
  children,
  className,
  end,
}: {
  children: ReactNode
  className?: string
  end?: ReactNode
}) {
  const shell = useShell()
  return (
    // A fixed height, matching the sidebar's header, so the bar never moves when the
    // sidebar button appears or the title changes.
    <header
      className={cx(
        'flex shrink-0 items-center gap-2 border-b border-line/40 px-3 pt-safe pb-2 md:h-16 md:px-6 md:py-0',
        className,
      )}
    >
      {shell && <ShellButtons shell={shell} />}
      <div className="flex h-11 min-w-0 flex-1 items-center">{children}</div>
      {end}
    </header>
  )
}

function ShellButtons({ shell }: { shell: Shell }) {
  const { menuOpen, setMenuOpen, sidebarOpen, toggleSidebar } = shell
  return (
    <>
      <button
        type="button"
        onClick={() => setMenuOpen(true)}
        aria-label="Open menu"
        aria-haspopup="dialog"
        aria-expanded={menuOpen}
        className={cx(iconButton, 'md:hidden')}
      >
        <Icon name="menu" className="size-6" />
      </button>
      {!sidebarOpen && (
        <button
          type="button"
          onClick={toggleSidebar}
          aria-label="Open sidebar"
          className={cx(iconButton, 'hidden rounded-xl md:grid')}
        >
          <Icon name="sidebar" />
        </button>
      )}
    </>
  )
}
