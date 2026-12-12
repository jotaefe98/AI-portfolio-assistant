// Runtime config for local development: `npm run dev` or the frontend-dev service.
// In the container, nginx serves this path from env vars instead, so the same build works
// in every environment. The API is on port 8000 of whichever host served this page, so a
// phone on the same network works too. Dev login matches the local backend's dev mode.
window.__APP_CONFIG__ = {
  apiBaseUrl: `${location.protocol}//${location.hostname}:8000`,
  devLogin: true,
}
