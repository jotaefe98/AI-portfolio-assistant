import type { ReactNode } from 'react'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { useShell, type Shell } from './shell'

const iconButton =
  'grid size-11 shrink-0 place-items-center rounded-full text-fg-muted transition-colors hover:bg-ink-800 hover:text-fg'

/**
 * The bar at the top of every signed-in screen: on phones the menu button; on larger
 * screens the button that reopens a closed sidebar. Then the title.
 */
export function TopBar({ children, className }: { children: ReactNode; className?: string }) {
  const shell = useShell()
  return (
    <header className={cx('flex items-center gap-2 px-3 pt-safe pb-3 md:px-6 md:pt-5', className)}>
      {shell && <ShellButtons shell={shell} />}
      <div className="flex min-w-0 flex-1 items-center">{children}</div>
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
