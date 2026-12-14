import { Wordmark } from '../design/Wordmark'
import { ThinkingDots } from '../design/ThinkingDots'
import { storedSidebarOpen } from './shell'

/**
 * What a reload shows while the session is checked: the chat screen's frame (sidebar as it
 * was left, top bar, chat backdrop), still empty, so a signed-in person never sees the
 * login page flash by. Nothing in it can be used yet, and it reads no session data.
 */
export function AppSkeleton() {
  const sidebarOpen = storedSidebarOpen()
  return (
    <div className="flex min-h-dvh" aria-busy="true">
      {sidebarOpen && (
        <aside
          aria-hidden="true"
          className="sticky top-0 hidden h-dvh w-72 shrink-0 flex-col border-r border-line/70 bg-ink-900 md:flex"
        >
          <div className="flex h-16 shrink-0 items-center border-b border-line/40 px-4">
            <Wordmark />
          </div>
          <div className="flex flex-col gap-3 p-4">
            {[70, 55, 80, 45].map((width) => (
              <div
                key={width}
                className="h-4 animate-pulse rounded-full bg-ink-800"
                style={{ width: `${width}%` }}
              />
            ))}
          </div>
        </aside>
      )}
      <div className="bg-chat-backdrop flex h-dvh min-w-0 flex-1 flex-col">
        <div className="h-16 shrink-0 border-b border-line/40" />
        <main className="grid flex-1 place-items-center">
          <ThinkingDots label="Loading" />
        </main>
      </div>
    </div>
  )
}
