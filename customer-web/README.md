# EstatePilot AI — Customer Website (Skyline Realty, demo)

React + Vite + TypeScript customer site for the fictional Miami agency **Skyline Realty**. All properties, prices,
addresses and appointments are **fictional demo data**; the UI says so in the footer, hero and listing pages.

## Run

```bash
npm install
cp .env.example .env        # optional; defaults point at http://localhost:8000/api/v1
npm run dev                 # http://localhost:5173
npm run typecheck
npm run build               # output in dist/
```

## Environment (public values only — never put secrets here)

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | Backend base URL (includes `/api/v1`) |
| `VITE_AGENCY_TIMEZONE` | `America/New_York` | Fallback timezone for slot display; must match backend `APPOINTMENT_TIMEZONE` |
| `VITE_ASSET_BASE_URL` | API origin | Origin for root-relative `image_urls` from the API |
| `VITE_ENABLE_DEMO_FALLBACK` | `false` | Dev only: if `true` and the API is unreachable, property reads use labelled mock data from `src/mocks`. Chat and booking are never faked. |

## Structure

```
src/api/         config.ts, client.ts (Axios, contract endpoints), adapters.ts (strict contract mapping), types.ts
src/components/  layout, home, properties, chat, booking, three (lazy R3F scene), ui
src/pages/       Home, Properties, PropertyDetail, Concierge, About, NotFound
src/mocks/       demoProperties.ts — isolated dev fallback, lazy-loaded, imported only by hooks/useProperties.ts
src/lib/         assets.ts (asset map, image URL resolver), format.ts
scripts/         contract-check.ts — runs the CONTRACT_HANDOFF.md sample payloads through the adapters
public/assets/placeholders/   code-drawn SVG placeholders (NOT generated images)
```

Commands: `npm run dev` · `npm run typecheck` · `npm run contract:check` · `npm run client:check` · `npm run build`

## Contract

Aligned to `CONTRACT_HANDOFF.md` (Agent 1). See `INTEGRATION_REPORT.md` for the endpoint-by-endpoint mapping.

## Behaviour rules implemented

- Recommendations, slots and assistant text are rendered only from backend responses; nothing is hardcoded.
- Booking confirmation appears only after `POST /appointments` succeeds; HTTP 409 (`APPOINTMENT_CONFLICT`) shows a "slot taken" message with a "See other times" button that reloads slots.
- Contact details are optional; follow-up consent is a separate, unchecked-by-default checkbox.
- Offline: clear banner, retry button, no fabricated slots or AI replies.
- 3D scene is lazy-loaded, only on md+ screens, WebGL-capable browsers, visible hero, and no reduced-motion preference.

## Replacing placeholder art

Drop images into `public/assets/generated/` using the filenames in `src/lib/assets.ts`
(`hero-miami-dusk.webp`, `featured-villa.webp`, `featured-tower.webp`, `featured-townhome.webp`). `SmartImage`
uses them automatically and falls back to the SVG placeholders if missing.
