import { createContext, useContext } from 'react'
import type { NumberedSource } from '../../domain/sources'

/** The source open in the sources panel, and the other sources of the same answer. */
export interface OpenSource {
  current: NumberedSource
  all: NumberedSource[]
}

export interface Shell {
  /** The slide-in menu on phones. */
  menuOpen: boolean
  setMenuOpen: (open: boolean) => void
  /** The sidebar on larger screens: open by default, remembered on this device. */
  sidebarOpen: boolean
  toggleSidebar: () => void
  /** The sources panel on the right: closed until a source is opened. */
  openSource: OpenSource | null
  showSource: (open: OpenSource) => void
  closeSource: () => void
}

export const ShellContext = createContext<Shell | null>(null)

/** The shell around signed-in screens; null on public ones (such as the status page). */
export function useShell(): Shell | null {
  return useContext(ShellContext)
}

export const SIDEBAR_KEY = 'jotabot.sidebar'

/** Whether the sidebar was left open on this device (open unless closed on purpose). */
export function storedSidebarOpen(): boolean {
  try {
    return localStorage.getItem(SIDEBAR_KEY) !== 'closed'
  } catch {
    return true
  }
}
