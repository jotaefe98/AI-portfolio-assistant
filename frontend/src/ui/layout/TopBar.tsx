import { useState, type ReactNode } from 'react'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { MenuDrawer } from './MenuDrawer'

/** The bar at the top of every signed-in screen: the menu button, then the title. */
export function TopBar({ children, className }: { children: ReactNode; className?: string }) {
  const [menuOpen, setMenuOpen] = useState(false)
  return (
    <header className={cx('flex items-center gap-2 px-3 pt-safe pb-3 md:px-6 md:pt-5', className)}>
      <button
        type="button"
        onClick={() => setMenuOpen(true)}
        aria-label="Open menu"
        aria-haspopup="dialog"
        aria-expanded={menuOpen}
        className="grid size-11 shrink-0 place-items-center rounded-full text-fg-muted transition-colors hover:bg-ink-800 hover:text-fg"
      >
        <Icon name="menu" className="size-6" />
      </button>
      <div className="flex min-w-0 flex-1 items-center">{children}</div>
      <MenuDrawer open={menuOpen} onOpenChange={setMenuOpen} />
    </header>
  )
}
