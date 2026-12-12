import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { RouterProvider, createMemoryRouter, type RouteObject } from 'react-router'
import { createFakeHealth } from '../adapters/fake/healthFake'
import { PortsContext } from '../hooks/portsContext'
import type { Ports } from '../ports'

export function fakePorts(overrides: Partial<Ports> = {}): Ports {
  return { health: createFakeHealth(), ...overrides }
}

function freshQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
}

/** Renders routes at a path, with the given ports (fakes by default) and a fresh cache. */
export function renderRoutes(routes: RouteObject[], path = '/', ports: Ports = fakePorts()) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <QueryClientProvider client={freshQueryClient()}>
      <PortsContext value={ports}>
        <RouterProvider router={router} />
      </PortsContext>
    </QueryClientProvider>,
  )
  return { router }
}

/** Renders one element at '/', for screens and components that need ports or a router. */
export function renderWithPorts(element: ReactElement, ports: Ports = fakePorts()) {
  return renderRoutes([{ path: '*', element }], '/', ports)
}
