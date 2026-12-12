import * as Dialog from '@radix-ui/react-dialog'
import { Icon } from '../design/Icon'
import { Wordmark } from '../design/Wordmark'
import { MenuContent } from './MenuContent'
import { useShell } from './shell'

/** Phones: the menu slides in from the left over the screen, which blurs behind it. */
export function MenuDrawer() {
  const shell = useShell()
  if (!shell) return null
  const { menuOpen, setMenuOpen } = shell
  return (
    <Dialog.Root open={menuOpen} onOpenChange={setMenuOpen}>
      <Dialog.Portal>
        <Dialog.Overlay className="animate-fade-in fixed inset-0 z-40 bg-ink-950/50 backdrop-blur-md md:hidden" />
        <Dialog.Content
          aria-describedby={undefined}
          className="animate-drawer-in fixed inset-y-0 left-0 z-50 flex w-[min(20rem,85vw)] flex-col bg-ink-900 ring-1 ring-line/70 outline-none md:hidden"
        >
          <div className="flex items-center justify-between px-4 pt-safe pb-2">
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
          <MenuContent label="Menu" onNavigate={() => setMenuOpen(false)} />
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
