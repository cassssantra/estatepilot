# Build / test report (2026-12-09, v0.2.0 — contract alignment)

- Node v24.23.0, npm 11.21.3
- `tsc -b --noEmit`: no errors
- `npm test` (vitest): 1 file, 27 tests passed
- `npm run build`: succeeded
    dist/assets/index-*.js        299.40 kB │ gzip:  97.02 kB
    dist/assets/Dashboard-*.js    445.35 kB │ gzip: 119.12 kB  (Recharts)
- Browser run (headless Chromium, 1280x1800) against `mock/server.mjs`: 10 checks passed
  (dashboard, leads filter/sort/empty, lead PATCH, conversations, property create/update/delete,
  appointment status/reschedule/409 conflict/delete, backend-unreachable error + retry).

Not verified: the real FastAPI backend, CORS with an absolute API URL, mobile layout in a real
browser, axe/Lighthouse audits. See INTEGRATION_REPORT.md §6–7.
