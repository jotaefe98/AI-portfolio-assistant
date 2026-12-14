import { type QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { RouterProvider, createMemoryRouter, type RouteObject } from 'react-router'
import { createFakeAssistant } from '../adapters/fake/assistantFake'
import { createFakeAuth } from '../adapters/fake/authFake'
import { createFakeHealth } from '../adapters/fake/healthFake'
import { createQueryClient } from '../app/queryClient'
import { PortsContext } from '../hooks/portsContext'
import type { Ports } from '../ports'

export function fakePorts(overrides: Partial<Ports> = {}): Ports {
  return { assistant: createFakeAssistant(), auth: createFakeAuth({ signedIn: true }), health: createFakeHealth(), ...overrides }
}

/** The app's own cache setup (including session expiry), without retries. */
function freshQueryClient() {
  return createQueryClient({ retry: false })
}

/** Renders routes at a path, with the given ports (fakes by default) and a fresh cache. */
export function renderRoutes(
  routes: RouteObject[],
  path = '/',
  ports: Ports = fakePorts(),
  { queryClient = freshQueryClient() }: { queryClient?: QueryClient } = {},
) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <QueryClientProvider client={queryClient}>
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
