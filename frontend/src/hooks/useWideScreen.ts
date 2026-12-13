import { useSyncExternalStore } from 'react'

// Tailwind's `md` breakpoint: from here on the layout has side panels, not drawers.
const WIDE = '(min-width: 48rem)'

function subscribe(onChange: () => void): () => void {
  if (typeof matchMedia !== 'function') return () => {}
  const query = matchMedia(WIDE)
  query.addEventListener('change', onChange)
  return () => query.removeEventListener('change', onChange)
}

/** True on screens wide enough for side panels. Without matchMedia (tests), false. */
export function useWideScreen(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => typeof matchMedia === 'function' && matchMedia(WIDE).matches,
    () => false,
  )
}
