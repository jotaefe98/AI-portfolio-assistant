import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { loadConfig } from './config.ts'

const config = loadConfig()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App apiBaseUrl={config.apiBaseUrl} />
  </StrictMode>,
)
