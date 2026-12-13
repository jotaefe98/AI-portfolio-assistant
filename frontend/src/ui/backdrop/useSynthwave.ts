import { useState } from 'react'

const KEY = 'jotabot.synthwave'

function stored(): boolean {
  try {
    return localStorage.getItem(KEY) === 'on'
  } catch {
    return false
  }
}

/** Whether the synthwave background is on: off by default, remembered in this browser. */
export function useSynthwave(): [on: boolean, toggle: () => void] {
  const [on, setOn] = useState(stored)
  const toggle = () =>
    setOn((was) => {
      try {
        localStorage.setItem(KEY, was ? 'off' : 'on')
      } catch {
        // Private browsing can refuse storage; the choice just is not remembered.
      }
      return !was
    })
  return [on, toggle]
}
