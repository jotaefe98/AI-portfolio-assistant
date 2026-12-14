import type { ReactNode } from 'react'
import { Wordmark } from '../design/Wordmark'
import { WelcomeBackdrop } from './WelcomeBackdrop'

/** A single message on the welcome backdrop: login states, the splash, fatal errors. */
export function CenteredCard({ children, footer }: { children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="relative isolate grid min-h-dvh place-items-center px-6 pt-safe pb-safe">
      <WelcomeBackdrop />
      <div className="animate-fade-in relative flex w-full max-w-md flex-col items-center gap-8 text-center">
        <Wordmark />
        <div className="w-full rounded-card bg-ink-900/60 p-7 shadow-2xl ring-1 shadow-black/40 ring-white/10 backdrop-blur-2xl sm:p-8">
          {children}
        </div>
        {footer}
      </div>
    </div>
  )
}
