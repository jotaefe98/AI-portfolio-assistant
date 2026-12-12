import * as Dialog from '@radix-ui/react-dialog'
import type { Source } from '../../domain/conversation'
import { Icon } from '../design/Icon'

interface SourcePanelProps {
  source: Source | null
  number: number
  onClose: () => void
}

/** The exact words an answer relied on: a bottom sheet on phones, a side panel on desktop. */
export function SourcePanel({ source, number, onClose }: SourcePanelProps) {
  return (
    <Dialog.Root open={source !== null} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-ink-950/60 backdrop-blur-sm" />
        <Dialog.Content
          className="fixed inset-x-0 bottom-0 z-50 max-h-[80dvh] overflow-y-auto rounded-t-card bg-ink-900 p-6 pb-safe ring-1 ring-line md:inset-y-0 md:right-0 md:left-auto md:max-h-none md:w-[26rem] md:rounded-none md:rounded-l-card md:pt-10"
        >
          <div className="mx-auto mb-5 h-1.5 w-12 rounded-full bg-ink-700 md:hidden" aria-hidden />
          {source && (
            <>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-xs font-medium tracking-wide text-fg-subtle uppercase">
                    Source {number}
                  </p>
                  <Dialog.Title className="mt-1 text-lg font-semibold">
                    {source.documentTitle}
                  </Dialog.Title>
                  <Dialog.Description className="mt-0.5 text-sm text-fg-muted">
                    {source.source}
                  </Dialog.Description>
                </div>
                <Dialog.Close
                  aria-label="Close"
                  className="grid size-9 shrink-0 place-items-center rounded-full text-fg-muted hover:bg-ink-800 hover:text-fg"
                >
                  <Icon name="close" />
                </Dialog.Close>
              </div>
              <blockquote className="mt-5 rounded-2xl border-l-4 border-violet bg-ink-850 p-4 text-[0.95rem] leading-relaxed">
                “{source.quote}”
              </blockquote>
              <p className="mt-4 text-xs text-fg-subtle">
                The exact words from the document that this answer relied on.
              </p>
            </>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
