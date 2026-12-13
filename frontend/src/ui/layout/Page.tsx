import type { ReactNode } from 'react'
import { TopBar } from './TopBar'

/**
 * A screen with the top bar and a title, centred on wide displays. Like the chat, only the
 * content scrolls: the bar and its line stay at the top.
 */
export function Page({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="flex h-dvh flex-col">
      <TopBar>
        <h1 className="truncate text-lg font-semibold">{title}</h1>
      </TopBar>
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-5 pt-4 pb-10 md:px-8">{children}</div>
      </main>
    </div>
  )
}
