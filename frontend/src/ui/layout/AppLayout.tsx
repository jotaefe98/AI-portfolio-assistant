import { NavLink, Outlet, useMatch, useNavigate } from 'react-router'
import { cx } from '../design/cx'
import { Icon, type IconName } from '../design/Icon'
import { Wordmark } from '../design/Wordmark'

const SECTIONS: Array<{ to: string; label: string; icon: IconName }> = [
  { to: '/', label: 'Home', icon: 'home' },
  { to: '/chats', label: 'Chats', icon: 'chats' },
  { to: '/settings', label: 'Settings', icon: 'settings' },
]

/**
 * The frame around every signed-in screen: a bottom bar on phones (hidden inside a chat,
 * which has its own back arrow) and a left rail on larger screens.
 */
export function AppLayout() {
  const navigate = useNavigate()
  const inChat = useMatch('/chat/*') !== null

  return (
    <div className="flex min-h-dvh flex-col md:flex-row">
      <nav
        aria-label="Main"
        className={cx(
          'fixed inset-x-0 bottom-0 z-20 border-t border-line/70 bg-ink-900/90 backdrop-blur-xl pb-safe',
          'md:static md:flex md:w-20 md:flex-col md:items-center md:gap-2 md:border-t-0 md:border-r md:py-5 lg:w-64 lg:items-stretch lg:px-4',
          inChat && 'max-md:hidden',
        )}
      >
        <div className="hidden md:mb-6 md:block lg:px-2">
          {/* Visibility sits on wrappers: the wordmark sets its own display. */}
          <span className="lg:hidden">
            <Wordmark compact />
          </span>
          <span className="hidden lg:block">
            <Wordmark />
          </span>
        </div>
        <ul className="grid grid-cols-4 items-center px-2 pt-2 md:flex md:flex-col md:gap-1 md:px-0 md:pt-0 lg:items-stretch">
          <li className="grid place-items-center md:mb-4 lg:block">
            <button
              type="button"
              onClick={() => navigate('/chat')}
              aria-label="New chat"
              className="bg-action hover:bg-action-strong grid size-11 place-items-center rounded-full text-white shadow-lg shadow-action/30 transition-colors lg:flex lg:h-11 lg:w-full lg:gap-2 lg:px-4"
            >
              <Icon name="plus" className="size-5 lg:hidden" />
              <span aria-hidden className="hidden items-center gap-2 text-sm font-medium lg:flex">
                <Icon name="plus" /> New chat
              </span>
            </button>
          </li>
          {SECTIONS.map((section) => (
            <li key={section.to}>
              <NavLink
                to={section.to}
                end={section.to === '/'}
                className={({ isActive }) =>
                  cx(
                    'flex flex-col items-center gap-1 rounded-2xl px-2 py-1.5 text-[0.7rem] font-medium transition-colors',
                    'lg:flex-row lg:gap-3 lg:px-4 lg:py-2.5 lg:text-sm',
                    isActive ? 'text-fg lg:bg-ink-800' : 'text-fg-subtle hover:text-fg-muted',
                  )
                }
              >
                <Icon name={section.icon} className="size-6 lg:size-5" />
                {section.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <main className={cx('flex min-w-0 flex-1 flex-col', !inChat && 'pb-24 md:pb-0')}>
        <Outlet />
      </main>
    </div>
  )
}
