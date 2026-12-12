import { QueryClientProvider } from '@tanstack/react-query'
import { MotionConfig } from 'motion/react'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider, createBrowserRouter } from 'react-router'
import { PortsContext } from '../hooks/portsContext'
import '../ui/design/tokens.css'
import { loadConfig } from './config'
import { buildHttpPorts } from './ports'
import { createQueryClient } from './queryClient'
import { routes } from './routes'

// Composition root: the only place that knows which adapters are real.
const config = loadConfig()
const ports = buildHttpPorts(config.apiBaseUrl, { devLogin: config.devLogin })
const queryClient = createQueryClient()
const router = createBrowserRouter(routes)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <PortsContext value={ports}>
        {/* Animations follow the device's reduce-motion setting. */}
        <MotionConfig reducedMotion="user">
          <RouterProvider router={router} />
        </MotionConfig>
      </PortsContext>
    </QueryClientProvider>
  </StrictMode>,
)
