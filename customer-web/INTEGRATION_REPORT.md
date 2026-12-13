# Integration Report — Customer Website ↔ FastAPI backend

Aligned to `CONTRACT_HANDOFF.md` (Agent 1). The existing UI, animations, 3D hero and asset pipeline were not redesigned.
This supersedes the "assumed shapes" section of `HANDOFF_REPORT.md`.

## Verification actually performed
- `tsc -b` (strict): clean. `vite build`: succeeds (3D chunk still lazy; mock data is its own 1.7 kB chunk loaded only on fallback).
- `npm run contract:check`: the exact sample payloads from the contract pass through the adapters (pagination envelope, slot fields, EST label, chat reply, appointment, rent price format).
- `npm run client:check`: the real Axios client against a small fake server that mimics the contract. It confirms query-param names, the POST body (incl. `lead_id`, `follow_up_consent`), 201 booking, 409 `APPOINTMENT_CONFLICT`, 422 `VALIDATION_ERROR`, 404, and chat.
- **Not done:** no run against the real FastAPI backend, no browser/visual QA, no 3D render check, no automated UI tests. The fake server is my reading of the contract, not Agent 1's code.

## Endpoint alignment
| Contract | Frontend | Notes |
|---|---|---|
| `GET /properties` | `api.listProperties` | Sends `search`, `property_type`, `listing_type`, `min_price`, `max_price`, `bedrooms`, `is_featured`, `status`, `page`, `page_size`, `sort_by`, `sort_order`. Reads `{items,total,page,page_size,total_pages}`. Defaults `status=available`, `page_size=12`. |
| `GET /properties/{id}` | `api.getProperty` | |
| `GET /appointments/available-slots` | `api.getAvailableSlots` | Reads `{timezone, slots[{scheduled_start, scheduled_end, display_label, available}]}`; drops `available:false`. First window uses the backend default; "Later dates / Earlier" pages via `start_date`/`end_date`. |
| `POST /appointments` | `api.bookAppointment` | Body now includes `lead_id`, `follow_up_consent` (default false), `notes`. Confirmation shown only after 201. |
| `POST /chat/message` | `api.sendChat` | Reads `assistant_message`, `recommendations`, `lead{lead_id,score,category,intent,follow_up_consent}`, `appointment`, `available_slots`. `conversation_id` carried across turns. |
| `GET /health` | `api.health` | Added; not used by UI yet. |
| `/crm/*` | not used | Out of scope for the customer site. |

## Type / behaviour changes
- `Property`: `image_urls`→`images`, plus `listingType`, `amenities`, `isFeatured`, `isDemo`, `demoDisclaimer`; status enum is now `available|under_offer|sold|rented|off_market`.
- `Page<T>` carries `page`, `pageSize`, `totalPages`. Adapters no longer guess aliases or accept bare arrays.
- Errors parsed from `{error:{code,message,details}}`; `APPOINTMENT_CONFLICT`/409 → conflict, 400/422 → validation, 404 → not_found.
- Slot times are formatted in the **backend timezone** (not the browser's) with the zone abbreviation shown.
- Property type filter now sends enum values (`condo`, `single_family`, …); removed the old `House` option that the backend does not have. Added a Buy/Rent filter, pagination, and debounced search.
- Rent listings show `/mo`; non-available statuses show a badge; sold/rented/off-market properties show "viewings closed" instead of the booking widget; amenities and `demo_disclaimer` are displayed.
- Chat: `lead_id` is stored and passed to booking. A property is attached to a chat-initiated booking only when that reply recommended exactly one property (my choice, not in the contract).
- Confirmation heading now reflects status: "Visit confirmed" only for `confirmed`, otherwise "Visit request received" (new bookings may come back `pending`).
- On a 409 the booking form keeps the message visible and offers "See other times" (previously the form closed and hid the message).

## Loading / error / empty states
Skeletons for the listings grid, property detail and slot picker; typing indicator in chat. Error banners with **Try again** on listings, featured, detail and slots; chat keeps its retry. Empty states: no matching properties (with Clear filters), no slots (with Later dates), no featured listings (falls back to newest available), sold/rented property.

## Mock data
Moved to `src/mocks/demoProperties.ts`, lazily imported only by `hooks/useProperties.ts`, used only when the API is unreachable **and** `VITE_ENABLE_DEMO_FALLBACK=true` (now `false` in `.env.example`). Only network failures trigger it, never 4xx/5xx. Chat and slots/booking are deliberately **not** mocked.

## Preserved
Layout, styling, Framer Motion animations, the R3F hero scene, and the `SmartImage` / `assets.ts` pipeline for Higgsfield files. As before, **no Higgsfield images were generated**; the hero and featured art are still the code-drawn SVG placeholders. Drop files at the paths in `src/lib/assets.ts` to use them.

## Open questions for Agent 1
1. **Image URLs:** samples are root-relative (`/assets/demo/…`). I resolve them against the API origin (override with `VITE_ASSET_BASE_URL`); if the backend doesn't serve them, cards show the SVG placeholder. Please confirm who hosts these files.
2. **`end_date` semantics** on available-slots (inclusive?) and whether the response is capped. I request 3-day windows.
3. **Shape of `available_slots` inside the chat reply** — documented only as `[]`. I assume the same slot objects as the slots endpoint.
4. `bedrooms` filter: exact or minimum match? UI labels it "N+" (as before).
5. Does `appointment` in the chat reply have the same shape as `AppointmentResponse`? Assumed yes.
6. `follow_up_consent` is sent on booking only; the chat flow gives no consent control.
7. CORS must allow `http://localhost:5173` (it is in the documented default).

## Known limitations
- Slot windows use the visitor's local date to build `start_date`; near midnight across timezones a window may be off by a day.
- `sort_by` is only used for the featured fallback; there is no sort control in the UI.
- Booking `notes` is sent by the client API but has no input field in the form.
