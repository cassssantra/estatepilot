# Handoff Report — Agent 3 (Customer Website)

## Pages / components completed
- Pages: Home (hero, value props, featured properties from API, about), Properties (search + type/price/bedroom filters synced to URL), Property detail (gallery, specs, backend-slot booking), AI Concierge full page, About, 404.
- Chat: floating concierge button + expanded panel (Esc closes), shared state with full-page concierge, `conversation_id` continuity, typing indicator, empty state with starter prompts, error + retry, offline state, property recommendation cards linking to detail pages, slot buttons only when returned by backend, inline booking form.
- Booking: slot picker (grouped by day) + form; conflict (409) handling; confirmation only after backend success.
- Layout: responsive header/mobile nav, skip link, footer with navigation and demo disclaimer.
- 3D: one R3F "architectural massing" scene (`components/three/HeroScene.tsx`), lazy chunk, gated as described in README.

## Higgsfield assets
**None were generated.** The Higgsfield connector available in this session was read-only (it lists models and history only), the account showed 0 credits on a free plan, and generation history was empty.
Placeholders in use (code-drawn SVGs, not photographs, not AI-generated):
- `public/assets/placeholders/hero.svg`
- `public/assets/placeholders/property-1.svg`, `property-2.svg`, `property-3.svg`

Target filenames for real assets (auto-picked up when present): `public/assets/generated/hero-miami-dusk.webp`, `featured-villa.webp`, `featured-tower.webp`, `featured-townhome.webp`.
Suggested prompts: warm-dusk modern Miami waterfront residence, editorial real-estate photography, no text/logos/watermarks.

## API consumed and EXPECTED shapes (assumed — pending Agent 1's final schemas)
Base: `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`)

- `GET /properties` params: `q, property_type, min_price, max_price, bedrooms, location` → array, or `{items|results|data|properties: Property[], total}`
- `GET /properties/{id}` → Property
  - Property: `id, title, description, price, property_type, bedrooms, bathrooms, area_sqft, city, locality, address, images[] (strings or {url}) | image_url, status, created_at, updated_at`
- `GET /appointments/available-slots` param: `property_id?` → array or `{items|slots|results}` of `{start|start_time|scheduled_start, end|end_time|scheduled_end, property_id?}`
- `POST /appointments` body: `{property_id, conversation_id, scheduled_start, scheduled_end, visitor_name, visitor_email, visitor_phone, follow_up_consent}` → appointment `{id, property_id, scheduled_start, scheduled_end, status}` (or wrapped in `appointment`). Expects HTTP 409 on slot conflict.
- `POST /chat/message` body `{conversation_id, message}` → `{conversation_id, assistant_message, recommendations: Property[], lead:{lead_id,score,category}, appointment, available_slots?|slots?}`
  - Slots in chat replies are read from `available_slots` or `slots` — **Agent 1 must confirm where offered slots appear in the chat response.**

Open contract questions for Agent 1: pagination params/envelope, filter param names, slot field names, chat slot field, error body format, CORS origin for `http://localhost:5173`.

## Environment variables
`VITE_API_BASE_URL`, `VITE_ENABLE_DEMO_FALLBACK` (see `.env.example`). No secrets.

## Commands
`npm install` · `npm run dev` · `npm run typecheck` · `npm run build`

## Build result
- `tsc -b` clean (strict mode); `vite build` succeeded.
- Bundles (gzip): app ≈ 38 kB, framer-motion ≈ 38 kB, vendor ≈ 54 kB, 3D chunk ≈ 219 kB (lazy, loaded only when the hero scene mounts).

## Known issues / not verified
- Not tested against a live backend or in a real browser: no visual/responsive QA, no accessibility audit tool run, and the 3D scene was not rendered here. Behaviour described above is from code, typecheck and build only.
- Adapters are tolerant guesses until Agent 1's schemas land.
- No Higgsfield imagery (see above); the hero currently shows a code-drawn placeholder.
- No automated tests are included.
- Fonts load from Google Fonts; self-host Manrope if offline use is needed.
