# Integration Report — CRM Dashboard vs. FastAPI contract

**Date:** 2026-12-09 · **CRM version:** 0.2.0 · **Contract:** `docs/CONTRACT_HANDOFF.md` (Agent 1)

The dashboard was not rebuilt. Layout, styling, navigation, tables, modals, toasts and existing
interactions are unchanged; the work is in the API layer (`src/api/*`), the data each page reads,
and the forms for operations the contract now supports.

## 1. Summary

| Area | Result |
|---|---|
| Endpoints wired | 15 of 15 CRM endpoints (#6–#20), plus customer `GET /appointments/available-slots` for rescheduling |
| Mock data in `src/` | None before, none now (see §4) |
| Contract mismatches fixed | 14 (see §2) |
| Contract gaps reported | 20 (see §6) |
| Type check / unit tests / build | Pass — 27 tests (see `BUILD_REPORT.md`) |
| Browser run | 10 end-to-end checks pass against the contract mock (§7) |
| Real backend | **Not exercised** — no running FastAPI instance was available |

## 2. Mismatches found and fixed

| # | Was | Contract | Fix |
|---|---|---|---|
| 1 | Sort direction sent as `order` | `sort_order` | `query()` in `endpoints.ts` |
| 2 | Leads sortable by `name`, `intent` | `sort_by`: `score`, `created_at`, `updated_at`, `budget_max` | Sortable columns are now Score, Budget, Created, Updated; unknown `sort` values in the URL fall back to `created_at` |
| 3 | Errors read from `detail` / `message` | `{ error: { code, message, details } }` | `errorMessage()` reads the envelope, appends validation `details`; `errorCode()` added (used for `APPOINTMENT_CONFLICT`) |
| 4 | Overview read `lead_breakdown`, `trend`, `recent_activity`, `consented_leads`, appointment *list* under `upcoming_appointments` | `hot_leads` / `warm_leads` / `cold_leads`, `upcoming_appointments` is a **count**, list is `upcoming_appointment_list`; no trend, activity or consent fields | `toOverview()` rewritten to the published names; new metrics shown (§3) |
| 5 | Lead `requirements` treated as a string | `list[string]` | Stored as a list; edited one per line |
| 6 | Lead fields `status`, `notes`, `source`, `score_breakdown`, `is_demo` ignored | In `LeadResponse` | Read, displayed, and (status, notes) editable |
| 7 | Lead PATCH limited to 9 fields | 14 fields incl. `email`, `phone`, `notes`, `follow_up_consent`, `status` | All 14 supported; **only changed fields are sent** |
| 8 | Property `city` fell back to `locality`; no `listing_type`, `amenities`, `is_featured` | Separate fields | Separate City / Locality inputs; listing type, amenities, featured added to form, table and filter |
| 9 | Property statuses `available, pending, sold, rented` | `available, under_offer, sold, rented, off_market` | From `src/api/contract.ts` |
| 10 | Property type was free text | 7-value enum | Select |
| 11 | Appointment statuses `scheduled, confirmed, completed, cancelled, no_show` | `pending, confirmed, completed, cancelled, rescheduled` | From `src/api/contract.ts` |
| 12 | Appointment PATCH sent `status` only; reschedule deliberately withheld | `AppointmentUpdate` accepts time, notes, visitor fields, with slot revalidation | Edit dialog with reschedule (§5) |
| 13 | Upcoming / past split done on the first 100 rows of one unfiltered list | `date_from`, `date_to` filters | Two filtered queries, refined to the minute in the browser |
| 14 | Conversation `title`, `status`, `channel`, message `recommended_property_ids`, linked `lead` ignored | In the contract | Shown in list and detail; `search` + `status` filters added |

Also: tolerant "guess the field name" lookups were removed wherever the contract publishes exact
names. They remain only for the three response models the contract names without a field list (§6.1).

## 3. Dashboard metrics → source

| Widget | Source |
|---|---|
| Total / Hot / Warm / Cold leads | `overview.total_leads`, `hot_leads`, `warm_leads`, `cold_leads` |
| Upcoming visits | `overview.upcoming_appointments` |
| "N leads allow follow-up" hint | `GET /crm/leads/stats` consent count (hidden if absent) |
| Avg. lead score *(new card)* | `overview.average_lead_score` |
| Properties / Available now / Conversations *(new cards)* | `overview.total_properties`, `available_properties`, `total_conversations` |
| Hot / Warm / Cold donut | same three counts |
| Leads by intent | `overview.leads_by_intent` |
| Upcoming appointments | `overview.upcoming_appointment_list` (+ property title lookup) |
| Recent leads | `overview.recent_leads` |
| Properties by locality *(new chart)* | `overview.properties_by_locality` |
| Lead pipeline *(new list)* | `GET /crm/leads/stats` status breakdown |
| Subtitle | `overview.demo_disclaimer` |
| **Lead trend** | **Derived**: no endpoint. Counted per day from `created_at` of the newest ≤100 leads (`GET /crm/leads?sort_by=created_at&page_size=100`). The panel says so, and states when it is capped. |
| **Recent activity** | **Derived**: no endpoint. Built from timestamps of recent leads, the latest 5 conversations and upcoming bookings. |

The "Score 75–100 / 40–74 / 0–39" hints were removed: the contract does not publish the thresholds.

## 4. Mock data

- **Application code (`src/`)**: the uploaded build contained no mock or sample data, and none was
  added. Absent values render as "—"; empty collections render an empty state.
- **`mock/server.mjs`** (new, dev-only): an in-memory stand-in for the backend implementing the
  contract, so the CRM can be run and tested without FastAPI (`npm run mock`). It is the single home
  of demo records, is never imported by `src/`, and is not in the production bundle.
- **`src/test/fixtures/contract.ts`** (new, test-only): sample payloads from the contract, used by unit tests only.

## 5. Operations

| Entity | List | Detail | Create | Update | Delete |
|---|---|---|---|---|---|
| Leads | ✅ search, category, intent, status, consent, sort, paging | ✅ + conversations + appointments + score breakdown | — not in contract | ✅ PATCH, changed fields only | — not in contract |
| Conversations | ✅ search, status, paging | ✅ messages, extracted fields, recommended properties, lead | — | — not in contract | — not in contract |
| Properties | ✅ search, status, listing type, paging | (edit dialog) | ✅ POST | ✅ PATCH, changed fields only | ✅ DELETE with confirmation |
| Appointments | ✅ upcoming / past | (edit dialog) | — no CRM create in contract | ✅ status (inline); visitor details, notes, reschedule (dialog) | ✅ DELETE with confirmation |

**Reschedule:** pick a date → free slots from `GET /appointments/available-slots?date=&property_id=`
→ PATCH `scheduled_start` / `scheduled_end`. A `409 APPOINTMENT_CONFLICT` shows the backend message,
keeps the dialog open and reloads the slots.

**Follow-up consent:** the contract makes it PATCH-able, so it is now an explicit checkbox on the
lead form with a warning that contact details are not consent. It is still never inferred. If CRM
staff should *not* be able to set it, remove the checkbox in `LeadDetail.tsx` (one block) — please confirm.

**States:** every list, detail view, dashboard panel and the slot picker has loading, error (with
Retry) and empty states; filtered-empty and truly-empty lists have different wording. Mutations
report success only after the API responds.

## 6. Missing or unspecified in the backend contract

### 6.1 Response shapes named but not defined (adapters guess; please publish)
1. **`LeadStatsResponse`** — only described in words. Field names for totals, breakdowns and consent counts are unknown. If the guess misses, the consent hint and the Lead pipeline list show empty; nothing breaks.
2. **`LeadDetailResponse`** — lead fields flat, or nested under `lead`? Both are accepted.
3. **`ConversationSummaryResponse`** — no field list. `message_count` and lead name are shown if present, otherwise "—" / "View lead".
4. **`PropertyCreate` / `PropertyUpdate`** — required fields unknown. The form requires title, price, type, city, locality, address, bedrooms, bathrooms, area; `is_demo` / `demo_disclaimer` are never sent.
5. **422 `details`** — assumed to be Pydantic's `[{loc, msg}]`.
6. **Error codes** — only `APPOINTMENT_CONFLICT`, `VALIDATION_ERROR`, `INTERNAL_ERROR` are named; codes for 400 and 404 are not.

### 6.2 Query behaviour not specified
7. **`sort_by` values for conversations and appointments** — not listed, so `sort_by` is **not sent** (an unknown value could be rejected with 422). Conversations use the backend's default order; appointments are sorted in the browser.
8. **`date_from` / `date_to`** — format (date vs datetime), inclusivity and timezone are unspecified. The CRM sends `YYYY-MM-DD` with a one-day overlap and refines client-side.
9. **`search`** — which fields it matches is unspecified (placeholders are generic for that reason).
10. **Upcoming/past appointments beyond 100 rows** — `page_size` max is 100; a notice appears if exceeded. A server-side `upcoming=true` filter or sort would remove the limit.

### 6.3 Missing functionality
11. **Lead trend / time series** — no endpoint (derived, §3).
12. **Activity feed** — no endpoint (derived, §3).
13. **Appointment responses carry `property_id` only** — no property title or lead name, so the CRM makes one `GET /crm/properties/{id}` per distinct property (cached). Embedding a property summary would remove these calls. Same for `recommended_property_ids` in messages.
14. **Leads: no create, no delete.** `source: crm_manual` exists as an enum value but there is no `POST /crm/leads`.
15. **Conversations: read-only.** No PATCH (e.g. archive) or DELETE although `status` has `archived`.
16. **No CRM appointment create.** Only the customer `POST /appointments` exists; it is not wired into the CRM.
17. **Authentication / authorization** — none (documented demo limitation). The `VITE_API_TOKEN` hook remains but must not hold a real secret.
18. **Property images** — no upload endpoint; and sample `image_urls` are relative (`/assets/demo/...`) with no stated host. The dev proxy forwards only `/api`, so such images fall back to the placeholder icon until the asset host is defined.

### 6.4 Behaviour to confirm
19. **Reschedule status** — does PATCHing a new time set `status: rescheduled` automatically? The CRM does not send it. Are any status transitions rejected?
20. **Deleting a property that has appointments** — cascade, null the FK, or reject? The UI shows whatever error the backend returns and then displays "Property unavailable" on orphaned appointments.

Smaller notes: Hot/Warm/Cold score thresholds and the rent price period (monthly?) are not published;
`GET /health` is available but not used by the CRM.

## 7. Verification

- `tsc -b --noEmit`: clean. `vitest`: 27 tests pass (adapters against contract payloads, query param names, error envelope, PATCH diffing, derived trend/activity).
- Browser (Chromium, 1280×1800) against `mock/server.mjs`: dashboard metrics; lead filter + `sort_by=budget_max&sort_order=desc`; empty state; lead PATCH body `{status, notes, follow_up_consent}` only, score updated from response; conversation list / detail with recommended properties; property create → partial PATCH `{status}` → delete; appointment status change, reschedule PATCH `{notes, scheduled_start, scheduled_end}`, 409 conflict handling, delete; backend-unreachable error state and Retry.
- **Not verified:** the real FastAPI backend, CORS with an absolute `VITE_API_BASE_URL`, mobile layout, accessibility audit. The mock encodes this report's reading of the contract, so items in §6 are the places most likely to differ.

## 8. Files changed

```
src/api/contract.ts        new   enums from the contract
src/api/types.ts           rewritten to the contract's tables
src/api/adapters.ts        rewritten: exact field names
src/api/client.ts          error envelope
src/api/endpoints.ts       sort_order, lead detail, slots, property-title lookup
src/lib/derive.ts          new   trend / activity / PATCH diff
src/pages/Dashboard.tsx    real metrics, derived panels, per-panel states
src/pages/Leads.tsx        status filter + column, contract sort fields
src/pages/LeadDetail.tsx   full PATCH form, score breakdown, appointments
src/pages/Conversations.tsx  title/status/channel, search + status filter
src/pages/Properties.tsx   locality, listing type, amenities, featured, enums
src/pages/Appointments.tsx date filters, edit + reschedule dialog
src/components/ui.tsx      status colours for new enums, total_pages
src/components/Timeline.tsx  recommended-property chips
src/test/*                 27 tests + test-only fixtures
mock/server.mjs            new   dev-only contract mock
docs/CONTRACT_HANDOFF.md   copy of the contract
INTEGRATION_HANDOFF.md     removed (superseded by this report)
```
