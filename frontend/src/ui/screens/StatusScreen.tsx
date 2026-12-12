import { useReadiness } from '../../hooks/useReadiness'
import { cx } from '../design/cx'
import { Page } from '../layout/Page'

/** System status: whether the backend and its dependencies are reachable. */
export function StatusScreen() {
  const { backend, checks } = useReadiness()
  const rows = [{ name: 'backend', state: backend === 'checking' ? 'checking…' : backend }, ...checks]
  return (
    <Page title="System status">
      <ul aria-label="System status" className="divide-y divide-line/60 rounded-card bg-ink-850 ring-1 ring-line/70">
        {rows.map((row) => (
          <li key={row.name} data-state={row.state} className="flex items-center justify-between px-5 py-4">
            <span className="text-fg-muted">{row.name}</span>
            <strong className={cx('font-medium', row.state === 'ok' ? 'text-ok' : row.state === 'checking…' ? 'text-fg-subtle' : 'text-danger')}>
              {row.state}
            </strong>
          </li>
        ))}
      </ul>
    </Page>
  )
}
