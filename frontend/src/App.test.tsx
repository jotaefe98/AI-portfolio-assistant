import { render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import App from './App'

function stubFetch(impl: () => Promise<Response>) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

const json = (status: number, body: unknown) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }))

async function rowFor(name: string) {
  const list = screen.getByRole('list', { name: 'System status' })
  return within(list).findByText(name)
}

describe('App', () => {
  it('calls the readiness endpoint on the configured backend', async () => {
    const fetchMock = stubFetch(() => json(200, { status: 'ok', checks: { database: 'ok' } }))
    render(<App apiBaseUrl="http://api.test" />)
    expect(await rowFor('database')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith('http://api.test/health/ready', expect.anything())
  })

  it('shows backend and database as ok', async () => {
    stubFetch(() => json(200, { status: 'ok', checks: { database: 'ok' } }))
    render(<App apiBaseUrl="http://api.test" />)
    expect((await rowFor('database')).parentElement).toHaveAttribute('data-state', 'ok')
    expect((await rowFor('backend')).parentElement).toHaveAttribute('data-state', 'ok')
  })

  it('shows the database as down when the backend reports 503', async () => {
    stubFetch(() => json(503, { status: 'unavailable', checks: { database: 'down' } }))
    render(<App apiBaseUrl="http://api.test" />)
    expect((await rowFor('database')).parentElement).toHaveAttribute('data-state', 'down')
  })

  it('shows the backend as unreachable when the request fails', async () => {
    stubFetch(() => Promise.reject(new TypeError('Failed to fetch')))
    render(<App apiBaseUrl="http://api.test" />)
    expect(await screen.findByText('unreachable')).toBeInTheDocument()
  })
})
