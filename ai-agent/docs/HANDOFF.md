# Integration Handoff: Agent 2 (LangGraph AI) ↔ Agent 1 (FastAPI)

## Option A: HTTP Integration via `AI_AGENT_URL` (Recommended)
Run Agent 2 as an HTTP service and point Agent 1's `AI_AGENT_URL` to it:

```bash
# Agent 2 service
BACKEND_API_URL=http://localhost:8000 uvicorn estatepilot_ai.api:app --host 0.0.0.0 --port 8001

# Agent 1 environment
AI_AGENT_URL=http://localhost:8001/api/v1/chat/message
AI_AGENT_TIMEOUT_SECONDS=15
```

- Exposed endpoints on Agent 2:
  - `GET /health` and `GET /api/v1/health`
  - `POST /api/v1/chat/message` (also aliased on `POST /chat` and `POST /`)
- Request (`ChatMessageRequest`): `{ "conversation_id": uuid | null, "message": "..." }`
- Response (`ChatMessageResponse`): exact Agent 1 contract (`conversation_id`, `assistant_message`, `recommendations`, `lead`, `appointment`, `available_slots`).
- Error envelope: `{ "error": { "code": "...", "message": "...", "details": ... } }` on HTTP `404` (`CONVERSATION_NOT_FOUND`), `422` (`VALIDATION_ERROR`), and `500` (`INTERNAL_ERROR`).

## Option B: Direct Library / `Agent1Gateway` Usage
```python
from estatepilot_ai import Agent1Gateway, AssistantService, ChatTurnInput

gateway = Agent1Gateway(base_url="http://localhost:8000")
assistant = AssistantService(gateway=gateway)
out = await assistant.handle_message(ChatTurnInput(conversation_id=body.conversation_id, message=body.message))
return out.to_contract_response()
```

`Agent1Gateway` also accepts `services=...` for in-process delegation if mounted inside Agent 1's FastAPI app.

## Ownership & Backend Mapping (`Agent1Gateway`)
Agent 1 owns PostgreSQL persistence (`conversations`, `messages`, `leads`, `appointments`) and deterministic lead scoring. Agent 2 performs **no duplicate persistence** and **no local lead scoring**.

| Method | Agent 1 Endpoint / Behavior |
|---|---|
| `load_conversation(id)` | `GET /api/v1/crm/conversations/{id}` → maps `messages`, `lead_id`, `lead`, and `extracted_fields`. Raises `ConversationNotFoundError` on 404. |
| `search_properties(criteria)` | `GET /api/v1/properties` → maps `listing_type`, `min_price`, `max_price`, `property_type`, `bedrooms`, `bathrooms`, `status=available`, `search`, `page`, `page_size`; parses `PaginatedResponse`. |
| `get_property_details(id)` | `GET /api/v1/properties/{id}` → returns `PropertyDetail` or `None` on 404. |
| `refresh_lead_score(data)` | `PATCH /api/v1/crm/leads/{lead_id}` when `lead_id` exists (triggers backend scoring); returns `None` when `lead_id` is `None` (no duplicate scoring). |
| `get_available_slots(query)` | `GET /api/v1/appointments/available-slots` → maps `start_date`, `end_date`, `property_id`; filters `available=True`; preserves `display_label` & `timezone`. |
| `book_appointment(request)` | `POST /api/v1/appointments` → sends `scheduled_start`, `scheduled_end`, `follow_up_consent`, `notes`; maps `201` → `confirmed`, `409` (`APPOINTMENT_CONFLICT`) → `conflict`. |
| `persist_conversation(request)` | Delegates to `services.persist_conversation` if in-process; in HTTP mode returns `PersistResult` without duplicating persistence. |
