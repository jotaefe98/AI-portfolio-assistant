import { useMemo, useState } from 'react'
import { Outlet, useLocation } from 'react-router'
import { SourceDrawer, SourceSidebar } from '../chat/SourcePanel'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { HomeWordmark } from './HomeWordmark'
import { MenuContent } from './MenuContent'
import { MenuDrawer } from './MenuDrawer'
import { SIDEBAR_KEY, ShellContext, storedSidebarOpen, type OpenSource, type Shell } from './shell'

/**
 * The frame around every signed-in screen. Larger screens get a sidebar beside the
 * content (open by default, closable, remembered); phones get the same menu as a drawer.
 * Sources open on the right: a panel beside the chat on wide screens, a drawer elsewhere.
 */
export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(storedSidebarOpen)
  // A source belongs to the screen it was opened from: on any other it is closed. A new
  // chat keeps its screen key when it gets its address, so the source stays open then.
  const location = useLocation()
  const screen = (location.state as { screenKey?: string } | null)?.screenKey ?? location.key
  const [opened, setOpened] = useState<{ source: OpenSource; at: string } | null>(null)
  const openSource = opened?.at === screen ? opened.source : null

  const shell = useMemo<Shell>(
    () => ({
      menuOpen,
      setMenuOpen,
      sidebarOpen,
      toggleSidebar: () =>
        setSidebarOpen((open) => {
          try {
            localStorage.setItem(SIDEBAR_KEY, open ? 'closed' : 'open')
          } catch {
            // Private browsing can refuse storage; the choice just is not remembered.
          }
          return !open
        }),
      openSource,
      showSource: (source) => setOpened({ source, at: screen }),
      closeSource: () => setOpened(null),
    }),
    [menuOpen, sidebarOpen, openSource, screen],
  )

  return (
    <ShellContext value={shell}>
      <div className="flex min-h-dvh">
        <aside
          aria-label="Sidebar"
          inert={!sidebarOpen}
          className={cx(
            'sticky top-0 hidden h-dvh shrink-0 overflow-hidden bg-ink-900 transition-[width] duration-300 ease-out md:block',
            sidebarOpen ? 'w-72 border-r border-line/70' : 'w-0',
          )}
        >
          <div className="flex h-full w-72 flex-col">
            <div className="flex h-16 shrink-0 items-center justify-between border-b border-line/40 px-4">
              <HomeWordmark />
              <button
                type="button"
                onClick={shell.toggleSidebar}
                aria-label="Close sidebar"
                className="grid size-10 place-items-center rounded-xl text-fg-muted transition-colors hover:bg-ink-800 hover:text-fg"
              >
                <Icon name="sidebar" />
              </button>
            </div>
            <MenuContent label="Sidebar menu" />
          </div>
        </aside>
        <div className="min-w-0 flex-1">
          <Outlet />
        </div>
        <SourceSidebar />
      </div>
      <MenuDrawer />
      <SourceDrawer />
    </ShellContext>
  )
}
