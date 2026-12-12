import type { ReactNode } from 'react'
import { TopBar } from './TopBar'

/** A scrolling screen with the top bar and a title, centred on wide displays. */
export function Page({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col">
      <TopBar>
        <h1 className="truncate text-lg font-semibold">{title}</h1>
      </TopBar>
      <main className="mx-auto w-full max-w-3xl px-5 pt-4 md:px-8">{children}</main>
    </div>
  )
}
