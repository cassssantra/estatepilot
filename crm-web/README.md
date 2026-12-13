# EstatePilot CRM (Agent 4 module)

React + Vite + TypeScript CRM dashboard for the fictional **Skyline Realty** demo. It consumes the FastAPI backend under `/api/v1/crm/*`.

> **Demo only.** All data is fictional. **This CRM has no authentication or authorization** — the shared contract defines none. Do not deploy it publicly or enter real personal data. (A `VITE_API_TOKEN` hook exists for a future bearer token, but anything `VITE_`-prefixed ships to the browser, so it is not a secret.)

## Quick start

```bash
npm install
cp .env.example .env     # adjust if your backend is not on http://localhost:8000
npm run dev              # http://localhost:5174 (proxies /api -> VITE_PROXY_TARGET)
npm run mock             # optional: dev-only stand-in backend on http://localhost:8000
npm test                 # vitest unit tests (adapters, formatting)
npm run build            # typecheck + production build into dist/
```

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `/api/v1` | API base incl. prefix. Use an absolute URL if not using the dev proxy (backend must allow CORS). |
| `VITE_PROXY_TARGET` | `http://localhost:8000` | Dev-server proxy target. |
| `VITE_API_TOKEN` | empty | Optional bearer token (see warning above). |

## Structure

- `docs/CONTRACT_HANDOFF.md` — the backend contract this build is aligned to.
- `src/api/contract.ts` — enums (statuses, types, sort fields) from the contract.
- `src/api/types.ts` — UI-facing types, isolated from the wire format.
- `src/api/adapters.ts` — **only** place that knows backend field names.
- `src/api/endpoints.ts`, `client.ts` — typed calls for every CRM endpoint; reads the `{error:{code,message,details}}` envelope.
- `src/lib/derive.ts` — dashboard trend / activity computed from real records (no endpoint exists for them).
- `mock/server.mjs` — **dev-only** in-memory contract mock. The only demo data in the repo; never imported by `src/`.
- `src/test/fixtures/` — test-only sample payloads.
- `src/pages/*` — Dashboard, Leads, LeadDetail, Conversations (list+detail), Properties, Appointments.
- `src/components/*` — layout, badges, tables states, modal, toasts, timeline.

## Behaviour notes

- Every figure comes from the backend; absent values render as "—", never as invented numbers. No fake data ships in the app.
- Lead **temperature** (Hot/Warm/Cold pill) and **follow-up consent** (shield badge) are always shown separately. Consent displays as given only if the backend sends literal `true`.
- Lead **temperature**, score and breakdown are read-only (the backend recomputes them on every lead PATCH). Follow-up consent is an explicit checkbox and is never inferred from contact details.
- Mutations (lead save, property create/edit/delete, appointment status/edit/reschedule/delete) report success only after the API responds; failures show the backend's message. PATCH bodies contain only changed fields.
- Search/filter/sort/pagination are sent as query params (`search`, `category`, `intent`, `status`, `follow_up_consent`, `listing_type`, `date_from`, `date_to`, `sort_by`, `sort_order`, `page`, `page_size`).
- Accessibility: labelled controls, `aria-sort`, focus-visible rings, modal Esc/focus handling, reduced-motion respected.

See `INTEGRATION_REPORT.md` for the contract review, endpoint mapping and backend gaps.
