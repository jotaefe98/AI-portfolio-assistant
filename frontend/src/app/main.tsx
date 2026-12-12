import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider, createBrowserRouter } from 'react-router'
import { PortsContext } from '../hooks/portsContext'
import '../ui/design/tokens.css'
import { loadConfig } from './config'
import { buildHttpPorts } from './ports'
import { routes } from './routes'

// Composition root: the only place that knows which adapters are real.
const config = loadConfig()
const ports = buildHttpPorts(config.apiBaseUrl)
const queryClient = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000 } } })
const router = createBrowserRouter(routes)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <PortsContext value={ports}>
        <RouterProvider router={router} />
      </PortsContext>
    </QueryClientProvider>
  </StrictMode>,
)
