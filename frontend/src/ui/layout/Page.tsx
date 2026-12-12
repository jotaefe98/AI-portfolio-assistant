import type { ReactNode } from 'react'

/** A scrolling screen with a title, centred on wide displays. */
export function Page({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mx-auto w-full max-w-3xl px-5 pt-safe md:px-8 md:pt-10">
      <h1 className="mt-4 mb-6 text-2xl font-semibold tracking-tight md:text-3xl">{title}</h1>
      {children}
    </div>
  )
}
