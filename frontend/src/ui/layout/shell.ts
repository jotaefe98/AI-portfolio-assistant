import { createContext, useContext } from 'react'

export interface Shell {
  /** The slide-in menu on phones. */
  menuOpen: boolean
  setMenuOpen: (open: boolean) => void
  /** The sidebar on larger screens: open by default, remembered on this device. */
  sidebarOpen: boolean
  toggleSidebar: () => void
}

export const ShellContext = createContext<Shell | null>(null)

/** The shell around signed-in screens; null on public ones (such as the status page). */
export function useShell(): Shell | null {
  return useContext(ShellContext)
}
