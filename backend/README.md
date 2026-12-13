# EstatePilot AI — Backend Module (Skyline Realty, Miami)

FastAPI + SQLAlchemy 2.x + PostgreSQL + Alembic backend for **EstatePilot AI**, an AI-powered real-estate sales assistant and lightweight CRM demo for the fictional agency **Skyline Realty (Miami)**.

> **Demo Data Disclaimer:** All seeded properties, leads, conversations, and appointments are fictional demo records (`is_demo = true`). They do not represent live or verified real-estate listings.
>
> **Demo Security Limitation:** CRM endpoints (`/api/v1/crm/*`) are intentionally open without authentication in this demo module and must not be deployed to production without adding authentication/RBAC.

---

## Project Structure

```text
estatepilot-backend/
  alembic/
    env.py
    script.py.mako
    versions/
      0001_initial_schema.py
  app/
    main.py
    core/
      config.py
      errors.py
    db/
      base.py
      session.py
    models/
      property.py
      lead.py
      conversation.py
      message.py
      appointment.py
    schemas/
      common.py
      property.py
      lead.py
      conversation.py
      appointment.py
      chat.py
      crm.py
    services/
      property_service.py
      lead_scoring.py
      appointment_service.py
      chat_service.py
      crm_service.py
    api/
      deps.py
      v1/
        router.py
        properties.py
        appointments.py
        chat.py
        crm.py
    seed/
      demo_data.py
    tests/
      conftest.py
      test_lead_scoring.py
      test_property_service.py
      test_appointments.py
      test_chat_api.py
      test_crm_api.py
      test_migrations_and_seed.py
  alembic.ini
  .env.example
  requirements.txt
  pytest.ini
  CONTRACT_HANDOFF.md
  HANDOFF_REPORT.md
  README.md
```

---

## Prerequisites

- Python 3.11+ (tested with Python 3.12)
- PostgreSQL 14+ running locally or accessible via `DATABASE_URL`

---

## Local Setup & Run Instructions

### Option A: Windows PowerShell

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 3. Configure environment variables
Copy-Item .env.example .env
# Edit .env and set DATABASE_URL to your PostgreSQL instance:
# DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/estatepilot

# 4. Run Alembic database migrations
alembic upgrade head

# 5. Seed fictional Miami demo data (idempotent; pass --reset to re-seed)
python -m app.seed.demo_data

# 6. Start the FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Option B: Linux / macOS Shell (bash/zsh)

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env and set DATABASE_URL to your PostgreSQL instance

# 4. Run Alembic database migrations
alembic upgrade head

# 5. Seed fictional Miami demo data
python -m app.seed.demo_data

# 6. Start the FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## API Documentation & Health Check

Once running on port `8000`:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/api/v1/openapi.json`
- Health Check: `GET http://localhost:8000/health` and `GET http://localhost:8000/api/v1/health`

See [CONTRACT_HANDOFF.md](./CONTRACT_HANDOFF.md) for the complete request/response schemas, pagination format, error envelope, and environment variables.

---

## Running Tests

Tests run in isolation using SQLite by default, or against a PostgreSQL test database when `TEST_DATABASE_URL` is set.

**Windows PowerShell:**
```powershell
pytest
```
To test against PostgreSQL:
```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/estatepilot_test"
pytest
```

**Linux / macOS Shell:**
```bash
pytest
```
To test against PostgreSQL:
```bash
TEST_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/estatepilot_test" pytest
```
