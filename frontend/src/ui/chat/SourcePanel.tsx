import * as Dialog from '@radix-ui/react-dialog'
import type { ReactNode } from 'react'
import { useWideScreen } from '../../hooks/useWideScreen'
import { aroundQuote, kindLabel, readable, sourceLabel } from '../../domain/sources'
import { cx } from '../design/cx'
import { Icon } from '../design/Icon'
import { useShell, type OpenSource } from '../layout/shell'

/** The open source: what it is, the whole section it comes from, the quote highlighted. */
function SourceDetails({
  open,
  onShow,
  close,
}: {
  open: OpenSource
  onShow: (open: OpenSource) => void
  close: ReactNode
}) {
  const { source, number } = open.current
  const kind = kindLabel(source.kind)
  const label = sourceLabel(source)
  const parts = source.context ? aroundQuote(source.context, source.quote) : null
  const sameDocument = open.all.filter(
    (other) => other.source.documentTitle === source.documentTitle && other.number !== number,
  )

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="flex items-center gap-2 text-xs font-medium tracking-wide text-fg-subtle uppercase">
            <span>Source {number}</span>
            {kind && (
              <span className="rounded-full bg-ink-800 px-2 py-0.5 tracking-normal normal-case text-fg-muted ring-1 ring-line/60">
                {kind}
              </span>
            )}
          </p>
          <h2 className="mt-2 text-lg leading-snug font-semibold">{label}</h2>
          {label !== source.documentTitle && (
            <p className="mt-1 text-sm text-fg-muted">{source.documentTitle}</p>
          )}
        </div>
        {close}
      </div>

      {parts ? (
        // The whole section, with the words the answer relied on highlighted.
        <p className="text-[0.95rem] leading-relaxed whitespace-pre-line text-fg-muted">
          {parts.before}
          <mark className="rounded bg-violet/25 px-0.5 text-fg ring-1 ring-violet/40">{parts.match}</mark>
          {parts.after}
        </p>
      ) : (
        <>
          {/* A plain card: what the answer relied on, word for word. */}
          <figure className="rounded-xl bg-ink-850 p-4 ring-1 ring-line/60">
            <figcaption className="mb-2 text-xs font-medium text-fg-subtle">Exact words</figcaption>
            <blockquote className="text-[0.95rem] leading-relaxed text-fg">{source.quote}</blockquote>
          </figure>
          {source.context && (
            <p className="text-[0.95rem] leading-relaxed whitespace-pre-line text-fg-muted">
              {readable(source.context)}
            </p>
          )}
        </>
      )}
      {parts && <p className="text-xs text-fg-subtle">Highlighted: the exact words this answer relied on.</p>}

      {sameDocument.length > 0 && (
        <nav aria-label="Also from this document" className="flex flex-col gap-2 border-t border-line/40 pt-4">
          <h3 className="text-xs font-medium tracking-wide text-fg-subtle uppercase">Also from this document</h3>
          {sameDocument.map((other) => (
            <button
              key={other.number}
              type="button"
              onClick={() => onShow({ current: other, all: open.all })}
              className="flex items-center gap-2 rounded-xl px-2 py-2 text-left text-sm text-fg-muted transition-colors hover:bg-ink-800 hover:text-fg"
            >
              <span className="grid size-5 shrink-0 place-items-center rounded-full bg-ink-700 text-[0.7rem] font-semibold text-fg">
                {other.number}
              </span>
              <span className="truncate">{sourceLabel(other.source)}</span>
            </button>
          ))}
        </nav>
      )}
    </div>
  )
}

const closeButton =
  'grid size-9 shrink-0 place-items-center rounded-full text-fg-muted transition-colors hover:bg-ink-800 hover:text-fg'

/** Larger screens: a panel on the right, beside the chat, like the chats sidebar on the left. */
export function SourceSidebar() {
  const shell = useShell()
  if (!shell) return null
  const { openSource, showSource, closeSource } = shell
  return (
    <aside
      aria-label="Source"
      inert={!openSource}
      className={cx(
        'sticky top-0 hidden h-dvh shrink-0 overflow-hidden bg-ink-900 transition-[width] duration-300 ease-out xl:block',
        openSource ? 'w-[26rem] border-l border-line/70' : 'w-0',
      )}
    >
      <div className="h-full w-[26rem] overflow-y-auto p-6">
        {openSource && (
          <SourceDetails
            open={openSource}
            onShow={showSource}
            close={
              <button type="button" aria-label="Close source" onClick={closeSource} className={closeButton}>
                <Icon name="close" />
              </button>
            }
          />
        )}
      </div>
    </aside>
  )
}

/** Phones: the source slides in from the right over the chat, like the menu from the left. */
export function SourceDrawer() {
  const shell = useShell()
  const wide = useWideScreen()
  if (!shell) return null
  const { openSource, showSource, closeSource } = shell
  return (
    // Never open on wide screens: there the panel shows it, and a dialog would lock the page.
    <Dialog.Root open={openSource !== null && !wide} onOpenChange={(open) => !open && closeSource()}>
      <Dialog.Portal>
        <Dialog.Overlay className="animate-fade-in fixed inset-0 z-40 bg-ink-950/50 backdrop-blur-md xl:hidden" />
        <Dialog.Content
          aria-describedby={undefined}
          className="animate-drawer-in-right fixed inset-y-0 right-0 z-50 w-[min(24rem,90vw)] overflow-y-auto bg-ink-900 px-5 pt-safe pb-safe ring-1 ring-line/70 outline-none xl:hidden"
        >
          <Dialog.Title className="sr-only">Source</Dialog.Title>
          {openSource && (
            <div className="pt-3">
              <SourceDetails
                open={openSource}
                onShow={showSource}
                close={
                  <Dialog.Close aria-label="Close source" className={closeButton}>
                    <Icon name="close" />
                  </Dialog.Close>
                }
              />
            </div>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
