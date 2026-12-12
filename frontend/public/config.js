// Runtime config for local development (`npm run dev`).
// In the container, nginx serves this path from the API_BASE_URL env var instead,
// so the same build works in every environment.
window.__APP_CONFIG__ = { apiBaseUrl: 'http://localhost:8000' }
