# EstatePilot AI — Integrated Monorepo

A unified demo application for the fictional premium Miami agency **Skyline Realty**.

> **Demo data:** Seeded properties, agents, leads, appointments and conversations are fictional. They are not verified live listings or actual availability.
>
> **Security note:** The CRM is protected by a single-admin login (username + password → JWT). Set the `ADMIN_*`, `JWT_SECRET` and `SERVICE_API_KEY` variables (see section 5b) before use. It is still a demo: there is no multi-user/RBAC, password reset or audit log, so do not enter real personal data without a full security review.

## 1. Architecture

```text
Visitor
  │
  ▼
customer-web (React + Vite :5173)
  │  /api/v1
  ▼
backend (FastAPI :8000) ───────────────► PostgreSQL
  │                                      │
  │ AI_AGENT_URL                         └─ properties, leads,
  ▼                                         conversations, messages,
ai-agent (LangGraph :8001)                  appointments
  │
  └── Agent1Gateway calls backend REST endpoints for grounded
      property search, lead refresh, slots and booking.

CRM operator
  │
  ▼
crm-web (React + Vite :5174)
  │  /api/v1 (Vite proxy in development)
  ▼
same backend :8000
```

**Ownership:** Backend is the source of truth for schemas, persistence, deterministic property matching, lead scoring and transactional appointment booking. LangGraph handles conversational extraction and response composition; it does not create a parallel database or invent inventory. Both frontends use the same backend contract.

## 2. Repository layout

- `backend/` — FastAPI, SQLAlchemy 2.x, PostgreSQL, Alembic, deterministic services and tests.
- `ai-agent/` — LangGraph assistant, Groq primary / Gemini fallback, REST adapter and tests.
- `customer-web/` — customer-facing real-estate website, property search, concierge chat and viewing flow.
- `crm-web/` — CRM dashboard for leads, conversations, properties and appointments.
- `docs/` — shared contract and integration instructions.

Original module source files and their handoff/build reports are preserved in their respective directories. The source ZIP uploads themselves are not modified.

## 3. Requirements

- Python 3.11+ (Python 3.12 recommended)
- Node.js 20+ and npm
- PostgreSQL 14+
- Optional: Groq and/or Gemini API key for live LLM responses. Without provider credentials, the AI service falls back to deterministic extraction/templates.

No Docker, Redis, Kubernetes, Ollama, n8n or paid calendar integration is required.

## 4. Local setup — Windows PowerShell

Open **four PowerShell terminals** from the repository root.

### A. Database

Create a PostgreSQL database named `estatepilot` (for example with pgAdmin or `createdb estatepilot`). Update the credentials in `.env` / `backend/.env`.

### B. Backend (terminal 1)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env: set DATABASE_URL and keep CORS_ORIGINS including ports 5173 and 5174.
alembic upgrade head
python -m app.seed.demo_data
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend docs: `http://localhost:8000/docs`  
Health: `http://localhost:8000/health`

### C. LangGraph AI service (terminal 2)

```powershell
cd ai-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Edit ai-agent/.env and set BACKEND_API_URL plus GROQ_API_KEY / GEMINI_API_KEY if available.
uvicorn estatepilot_ai.api:app --reload --host 0.0.0.0 --port 8001
```

The AI service loads its local `.env`. Configure at least one provider key + model ID to enable live LLM output. Provider/model identifiers are configurable; confirm availability in the provider console.

### D. Customer website (terminal 3)

```powershell
cd customer-web
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`.

### E. CRM dashboard (terminal 4)

```powershell
cd crm-web
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5174`.

**Important AI connection:** Backend `backend/.env` must contain:
`AI_AGENT_URL=http://localhost:8001/api/v1/chat/message`
Restart the backend after changing `.env`. The backend continues to own chat persistence and deterministic scoring. Its default AI delegation timeout is 50 seconds to allow the configured LLM fallback chain to complete. If the AI service is unavailable, the backend's deterministic fallback chat path is used.

## 5. Environment configuration

The root `.env.example` is the consolidated reference. Each service also has its own `.env.example` so each can be started independently.

- Backend reads `backend/.env`.
- AI service reads `ai-agent/.env`.
- Customer site reads `customer-web/.env`.
- CRM reads `crm-web/.env`.

Never commit `.env` files. Never place provider keys or database credentials in frontend `VITE_*` variables. Frontend environment variables are public and bundled into browser assets.

### 5b. Admin login (CRM)

The customer site's **Admin Login** tab opens the CRM (`VITE_CRM_URL` in `customer-web/.env`), which shows a sign-in screen. Configure these in `backend/.env`:

```
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=<output of: python scripts/hash_password.py>   # recommended
ADMIN_PASSWORD=                                                    # dev-only alternative
JWT_SECRET=<python -c "import secrets;print(secrets.token_urlsafe(48))">
SERVICE_API_KEY=<random string>   # must also be set in ai-agent/.env
```

If `ADMIN_USERNAME`, a password/hash or a 32+ character `JWT_SECRET` is missing, login returns 503 and every `/crm/*` route stays locked (fail-closed). The AI service authenticates to `/crm/*` with the `X-Service-Key` header, so it needs the same `SERVICE_API_KEY`. Login attempts are limited to 5 failures per IP per 5 minutes (in-memory, per process).

## 6. API surface

Base prefix: `/api/v1`

### Customer endpoints
- `GET /properties`
- `GET /properties/{property_id}`
- `GET /appointments/available-slots`
- `POST /appointments`
- `POST /chat/message`

### Auth endpoints

- `POST /auth/login` — `{username, password}` → `{access_token, token_type, expires_in, username}`
- `GET /auth/me` — validate the current bearer token

### CRM endpoints (require `Authorization: Bearer <token>` or `X-Service-Key`)
- `GET /crm/dashboard/overview`
- `GET /crm/leads`
- `GET /crm/leads/{lead_id}`
- `PATCH /crm/leads/{lead_id}`
- `GET /crm/leads/stats`
- `GET /crm/conversations`
- `GET /crm/conversations/{conversation_id}`
- `GET /crm/properties`
- `POST /crm/properties`
- `GET /crm/properties/{property_id}`
- `PATCH /crm/properties/{property_id}`
- `DELETE /crm/properties/{property_id}`
- `GET /crm/appointments`
- `PATCH /crm/appointments/{appointment_id}`
- `DELETE /crm/appointments/{appointment_id}`

Health: `GET /health` and `GET /api/v1/health`. OpenAPI: `/docs`.

See `backend/CONTRACT_HANDOFF.md` and `docs/SHARED_INTEGRATION_CONTRACT.txt` for exact schemas, pagination, error envelope and business rules.

## 7. Business and safety rules preserved

- Recommendations are returned from backend/database records only.
- Deterministic backend code owns property matching, lead scoring and appointment scheduling.
- Contact information never implies follow-up consent.
- Lead temperature and follow-up consent are separate.
- Lack of contact information alone does not force a lead into Cold.
- Slots are loaded from the backend, revalidated before booking and protected against double booking.
- Booking confirmation is shown only after backend persistence succeeds.
- No matching inventory means the visitor is told honestly; the app does not fabricate a property.
- CRM-only data, prompts, keys and stack traces must not be exposed to visitors.

## 8. Verification status

The source modules include their own reports:

- Backend: `backend/HANDOFF_REPORT.md` — backend test suite was reported as passing against isolated SQLite test databases. PostgreSQL-specific behavior still needs verification against a live PostgreSQL server.
- AI: `ai-agent/docs/MISMATCH_RESOLUTION_REPORT.md` — 43 tests reported passing with mocked LLM transports / fake backend; live provider calls were not exercised.
- CRM: `crm-web/BUILD_REPORT.md` — typecheck, 27 unit tests, build and 10 browser checks reported passing against its contract mock. Real FastAPI backend was not exercised.
- Customer website: `customer-web/INTEGRATION_REPORT.md` — typecheck, build, contract adapter checks and Axios client checks reported passing against a fake server. Real FastAPI backend and browser visual QA were not performed.

These are module-reported results, **not a claim that the combined monorepo has passed end-to-end testing**. Run the checks below in the integrated layout.

### Backend tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest
```

### AI tests

```powershell
cd ai-agent
.\.venv\Scripts\Activate.ps1
pytest
python scripts/run_sample_flows.py
```

### Frontend checks

```powershell
cd customer-web
npm run typecheck
npm run contract:check
npm run client:check
npm run build

cd ..\crm-web
npm test
npm run typecheck
npm run build
```

## 9. Deployment checklist

- **PostgreSQL / Neon:** Create a database, set a secure `DATABASE_URL`, run `alembic upgrade head`, then seed only demo data if desired. Validate migrations and transactional booking against PostgreSQL.
- **Backend / Render:** Deploy `backend/` as a Python web service. Build/install from `backend/requirements.txt`; start with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set all backend environment variables in the host dashboard. Set `CORS_ORIGINS` to the exact deployed frontend origins.
- **AI service / Render (if separate):** Deploy `ai-agent/` as a second Python web service; install `requirements.txt` (or `requirements-dev.txt`) and start `uvicorn estatepilot_ai.api:app --host 0.0.0.0 --port $PORT`. Set `BACKEND_API_URL`, provider keys and model IDs. Then set backend `AI_AGENT_URL` to the AI service's public chat endpoint.
- **Customer frontend / Vercel:** Import `customer-web/` as the project root; build command `npm run build`, output `dist`. Set `VITE_API_BASE_URL` to the deployed backend `/api/v1` URL and `VITE_ASSET_BASE_URL` if needed.
- **CRM frontend / Vercel:** Import `crm-web/` as a separate Vercel project; build command `npm run build`, output `dist`. Set `VITE_API_BASE_URL` to the deployed backend `/api/v1` URL (absolute URL outside the Vite dev proxy).
- Configure HTTPS, exact CORS origins, provider secrets, database backups, logging/monitoring, rate limits and authentication/RBAC before public launch.

Hosting free tiers, quotas, sleeping behavior, build limits and database limits change frequently. Check current provider plans before relying on free hosting; no unlimited free deployment is promised.

## 10. Known limitations

1. CRM auth is a single shared admin account (no per-user accounts, RBAC, MFA, password reset or audit log). The login rate limit is in-memory and per process.
2. All seeded inventory and CRM records are fictional demo data.
3. No real estate feed, MLS integration, payment processing, mortgage underwriting or legal advice is included.
4. Customer image URLs may fall back to local SVG placeholders when no real image asset is served.
5. Live Groq/Gemini behavior requires valid credentials and provider-supported model IDs.
6. The combined stack has not been verified end-to-end against a live PostgreSQL database and both real frontends in this packaging step.
