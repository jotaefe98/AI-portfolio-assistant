import { useEffect, useState } from 'react'
import { fetchReadiness, type Readiness } from './api'

type State =
  | { kind: 'loading' }
  | { kind: 'loaded'; readiness: Readiness }
  | { kind: 'unreachable' }

export default function App({ apiBaseUrl }: { apiBaseUrl: string }) {
  const [state, setState] = useState<State>({ kind: 'loading' })

  useEffect(() => {
    const controller = new AbortController()
    fetchReadiness(apiBaseUrl, controller.signal)
      .then((readiness) => setState({ kind: 'loaded', readiness }))
      .catch(() => {
        if (!controller.signal.aborted) setState({ kind: 'unreachable' })
      })
    return () => controller.abort()
  }, [apiBaseUrl])

  return (
    <main>
      <h1>AI Portfolio Assistant</h1>
      <p>System status</p>
      <ul aria-label="System status">
        <StatusRow name="backend" state={statusOfBackend(state)} />
        {state.kind === 'loaded' &&
          Object.entries(state.readiness.checks).map(([name, value]) => (
            <StatusRow key={name} name={name} state={value} />
          ))}
      </ul>
    </main>
  )
}

function statusOfBackend(state: State): string {
  if (state.kind === 'loading') return 'checking…'
  return state.kind === 'loaded' ? 'ok' : 'unreachable'
}

function StatusRow({ name, state }: { name: string; state: string }) {
  return (
    <li data-state={state}>
      <span>{name}</span>: <strong>{state}</strong>
    </li>
  )
}
