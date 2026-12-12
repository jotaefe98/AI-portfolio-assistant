import type { ReactNode } from 'react'
import { Wordmark } from '../design/Wordmark'

/** A single message on the chat backdrop: login states, the splash, fatal errors. */
export function CenteredCard({ children }: { children: ReactNode }) {
  return (
    <div className="bg-chat-backdrop grid min-h-dvh place-items-center px-6 pt-safe pb-safe">
      <div className="flex w-full max-w-sm flex-col items-center gap-6 text-center">
        <Wordmark />
        <div className="w-full rounded-card bg-ink-900/70 p-6 ring-1 ring-line/70 backdrop-blur-xl">
          {children}
        </div>
      </div>
    </div>
  )
}
