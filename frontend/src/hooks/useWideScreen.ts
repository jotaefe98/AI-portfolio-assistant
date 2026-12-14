import { useSyncExternalStore } from 'react'

// Tailwind's `xl` breakpoint. The source panel (26rem) sits beside the chat only from here:
// next to the open sidebar (18rem) it would leave the chat too narrow on smaller screens,
// so below this it opens as a drawer over the chat, as on phones.
const WIDE = '(min-width: 80rem)'

function subscribe(onChange: () => void): () => void {
  if (typeof matchMedia !== 'function') return () => {}
  const query = matchMedia(WIDE)
  query.addEventListener('change', onChange)
  return () => query.removeEventListener('change', onChange)
}

/** True on screens wide enough for the source panel beside the chat. Without matchMedia (tests), false. */
export function useWideScreen(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => typeof matchMedia === 'function' && matchMedia(WIDE).matches,
    () => false,
  )
}
