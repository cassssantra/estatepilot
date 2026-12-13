# ESTATEPILOT AI — AGENT 1 EARLY CONTRACT HANDOFF

Source of truth published by **Agent 1 (Backend Engineer)** for **Agents 2, 3, and 4**.
All endpoints are prefixed with `/api/v1` (except `GET /health`).

---

## 1. Environment Variables

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `EstatePilot AI Backend` | Service title |
| `APP_ENV` | `development` | `development` \| `staging` \| `production` |
| `DEBUG` | `false` | Enables SQL echo & verbose debug flag |
| `API_V1_PREFIX` | `/api/v1` | API base path |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/estatepilot` | PostgreSQL SQLAlchemy 2.x connection string |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Allowed frontend origins (comma-separated or JSON array) |
| `AI_AGENT_URL` | `""` | Optional Agent 2 LangGraph service endpoint for `/api/v1/chat/message` |
| `AI_AGENT_TIMEOUT_SECONDS` | `15` | Timeout for optional Agent 2 delegation |
| `APPOINTMENT_TIMEZONE` | `America/New_York` | Agency timezone for viewing slots |
| `APPOINTMENT_SLOT_DURATION_MINUTES` | `60` | Viewing slot length |
| `APPOINTMENT_DAY_START_HOUR` | `9` | First slot start hour (24h) |
| `APPOINTMENT_DAY_END_HOUR` | `18` | Last slot end hour (24h, last start = 17:00 for 60m slots) |

---

## 2. Database Tables & Exact Fields

### `properties` (SQLAlchemy model: `Property`)
- `id`: `UUID` (PK)
- `title`: `string`
- `description`: `string`
- `price`: `float` (`Numeric(14, 2)` in DB)
- `property_type`: `string` (`condo` | `penthouse` | `villa` | `townhouse` | `single_family` | `apartment` | `commercial`)
- `listing_type`: `string` (`sale` | `rent`, default `sale`)
- `bedrooms`: `int`
- `bathrooms`: `float`
- `area_sqft`: `int`
- `city`: `string`
- `locality`: `string`
- `address`: `string` (fictional demo address)
- `amenities`: `list[string]`
- `image_urls`: `list[string]`
- `status`: `string` (`available` | `under_offer` | `sold` | `rented` | `off_market`)
- `is_featured`: `bool`
- `is_demo`: `bool` (always `true` for seeded demo inventory)
- `demo_disclaimer`: `string`
- `created_at`: `datetime` (ISO 8601 UTC)
- `updated_at`: `datetime` (ISO 8601 UTC)

### `leads` (SQLAlchemy model: `Lead`)
- `id`: `UUID` (PK)
- `name`: `string | null`
- `email`: `string | null`
- `phone`: `string | null`
- `intent`: `string` (`buy` | `rent` | `sell` | `unknown`)
- `budget_min`: `float | null`
- `budget_max`: `float | null`
- `preferred_location`: `string | null`
- `property_type`: `string | null`
- `bedrooms`: `int | null`
- `timeline`: `string | null` (`immediate` | `1_3_months` | `3_6_months` | `6_plus_months` | `exploring`)
- `requirements`: `list[string]`
- `notes`: `string | null`
- `score`: `int` (`0..100`)
- `score_breakdown`: `object` (`intent`, `budget`, `timeline`, `requirements`, `contact_consent`, `engagement`)
- `category`: `string` (`Hot` | `Warm` | `Cold`)
- `follow_up_consent`: `bool` (default `false`; never inferred from email/phone)
- `status`: `string` (`new` | `contacted` | `qualified` | `viewing_scheduled` | `closed_won` | `closed_lost`)
- `source`: `string` (`ai_chat` | `website_form` | `crm_manual` | `demo_seed`)
- `is_demo`: `bool`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### `conversations` (SQLAlchemy model: `Conversation`)
- `id`: `UUID` (PK)
- `lead_id`: `UUID | null` (FK -> `leads.id`)
- `title`: `string | null`
- `channel`: `string` (default `web_chat`)
- `status`: `string` (`active` | `completed` | `archived`)
- `extracted_fields`: `object`
- `is_demo`: `bool`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### `messages` (SQLAlchemy model: `Message`)
- `id`: `UUID` (PK)
- `conversation_id`: `UUID` (FK -> `conversations.id`)
- `role`: `string` (`user` | `assistant` | `system`)
- `content`: `string`
- `recommended_property_ids`: `list[UUID]`
- `timestamp`: `datetime` (maps to `created_at` column)

### `appointments` (SQLAlchemy model: `Appointment`)
- `id`: `UUID` (PK)
- `lead_id`: `UUID | null` (FK -> `leads.id`)
- `conversation_id`: `UUID | null` (FK -> `conversations.id`)
- `property_id`: `UUID | null` (FK -> `properties.id`)
- `scheduled_start`: `datetime` (ISO 8601 UTC)
- `scheduled_end`: `datetime` (ISO 8601 UTC)
- `visitor_name`: `string | null`
- `visitor_email`: `string | null`
- `visitor_phone`: `string | null`
- `notes`: `string | null`
- `status`: `string` (`pending` | `confirmed` | `completed` | `cancelled` | `rescheduled`)
- `is_demo`: `bool`
- `created_at`: `datetime`
- `updated_at`: `datetime`

---

## 3. Standard Pagination & Error Formats

### Pagination Envelope (all paginated list endpoints)
```json
{
  "items": [],
  "total": 12,
  "page": 1,
  "page_size": 10,
  "total_pages": 2
}
```
Query parameters for lists: `page` (default `1`), `page_size` (default `12` or `20`, max `100`), `sort_by`, `sort_order` (`asc` | `desc`).

### Standard Error Response Format
```json
{
  "error": {
    "code": "APPOINTMENT_CONFLICT",
    "message": "The requested viewing slot is no longer available.",
    "details": null
  }
}
```
HTTP status codes:
- `200 OK` — read, update, chat
- `201 Created` — create property / create appointment
- `400 Bad Request` — invalid business input (e.g., past slot, invalid time window)
- `404 Not Found` — resource UUID not found
- `409 Conflict` — double-booking / slot overlap
- `422 Unprocessable Entity` — Pydantic request validation error (wrapped in standard `error` envelope with `code: "VALIDATION_ERROR"`)
- `500 Internal Server Error` — unexpected error (`code: "INTERNAL_ERROR"`, no stack trace exposed)

---

## 4. Exact Endpoint Contracts

### Health
- `GET /health` and `GET /api/v1/health`
```json
{
  "status": "ok",
  "service": "EstatePilot AI Backend",
  "database": "connected",
  "demo_mode": true
}
```

### Customer API
1. `GET /api/v1/properties`
   Query params: `search`, `city`, `locality`, `property_type`, `listing_type`, `status`, `min_price`, `max_price`, `bedrooms`, `bathrooms`, `min_area_sqft`, `is_featured`, `page`, `page_size`, `sort_by` (`price`|`created_at`|`bedrooms`|`area_sqft`), `sort_order` (`asc`|`desc`).
   Response: `PaginatedResponse[PropertyResponse]`

2. `GET /api/v1/properties/{property_id}`
   Response: `PropertyResponse`

3. `GET /api/v1/appointments/available-slots`
   Query params: `date` (`YYYY-MM-DD`, optional; defaults to next 3 business/calendar days from tomorrow or `start_date`), `start_date`, `end_date`, `property_id` (optional).
   Response:
   ```json
   {
     "timezone": "America/New_York",
     "property_id": null,
     "slots": [
       {
         "scheduled_start": "2026-12-12T14:00:00Z",
         "scheduled_end": "2026-12-12T15:00:00Z",
         "display_label": "Sat, Dec 12 · 9:00 AM - 10:00 AM EST",
         "available": true
       }
     ]
   }
   ```

4. `POST /api/v1/appointments` (HTTP 201)
   Request:
   ```json
   {
     "property_id": "uuid-or-null",
     "lead_id": "uuid-or-null",
     "conversation_id": "uuid-or-null",
     "scheduled_start": "2026-12-12T14:00:00Z",
     "scheduled_end": "2026-12-12T15:00:00Z",
     "visitor_name": "Jordan Rivera",
     "visitor_email": "jordan@example.com",
     "visitor_phone": "+1-305-555-0199",
     "follow_up_consent": false,
     "notes": "Interested in bay view units"
   }
   ```
   Response: `AppointmentResponse` (HTTP 201) or HTTP 409 `APPOINTMENT_CONFLICT`.

5. `POST /api/v1/chat/message` (HTTP 200)
   Request:
   ```json
   {
     "conversation_id": null,
     "message": "I'm looking for a 2-bedroom condo in Miami under $900,000"
   }
   ```
   Response:
   ```json
   {
     "conversation_id": "uuid",
     "assistant_message": "I found 2 demo listings in Miami matching a 2-bedroom condo under $900,000...",
     "recommendations": [
       {
         "id": "uuid",
         "title": "Brickell Bayfront Glass Residence (Demo)",
         "price": 845000.0,
         "property_type": "condo",
         "listing_type": "sale",
         "bedrooms": 2,
         "bathrooms": 2.0,
         "area_sqft": 1340,
         "city": "Miami",
         "locality": "Brickell",
         "address": "1450 Demo Brickell Bay Dr, Unit 2402, Miami, FL 33131",
         "image_urls": ["/assets/demo/brickell-condo-1.jpg"],
         "status": "available",
         "is_demo": true
       }
     ],
     "lead": {
       "lead_id": "uuid",
       "score": 55,
       "category": "Warm",
       "intent": "buy",
       "follow_up_consent": false
     },
     "appointment": null,
     "available_slots": []
   }
   ```

### CRM API
Note: Demo mode — CRM endpoints are open without production authentication (explicitly documented as a demo limitation).

6. `GET /api/v1/crm/dashboard/overview`
   Response:
   ```json
   {
     "total_leads": 8,
     "hot_leads": 3,
     "warm_leads": 3,
     "cold_leads": 2,
     "average_lead_score": 61.5,
     "total_properties": 10,
     "available_properties": 8,
     "total_conversations": 5,
     "upcoming_appointments": 3,
     "leads_by_category": [{"category": "Hot", "count": 3}, {"category": "Warm", "count": 3}, {"category": "Cold", "count": 2}],
     "leads_by_intent": [{"intent": "buy", "count": 6}, {"intent": "rent", "count": 2}],
     "properties_by_locality": [{"locality": "Brickell", "count": 3}],
     "recent_leads": [],
     "upcoming_appointment_list": [],
     "demo_disclaimer": "All metrics reflect fictional Skyline Realty demo records."
   }
   ```

7. `GET /api/v1/crm/leads`
   Query params: `search`, `category` (`Hot`|`Warm`|`Cold`), `intent`, `status`, `follow_up_consent`, `min_score`, `max_score`, `page`, `page_size`, `sort_by` (`score`|`created_at`|`updated_at`|`budget_max`), `sort_order`.
   Response: `PaginatedResponse[LeadResponse]`

8. `GET /api/v1/crm/leads/stats`
   Response: `LeadStatsResponse` (totals, average score, category breakdown, intent breakdown, status breakdown, consent counts).

9. `GET /api/v1/crm/leads/{lead_id}`
   Response: `LeadDetailResponse` (includes `lead` fields plus `conversations` summaries and `appointments`).

10. `PATCH /api/v1/crm/leads/{lead_id}`
    Request: partial update (`name`, `email`, `phone`, `intent`, `budget_min`, `budget_max`, `preferred_location`, `property_type`, `bedrooms`, `timeline`, `requirements`, `notes`, `follow_up_consent`, `status`). Recomputes deterministic `score`, `score_breakdown`, and `category` automatically!
    Response: `LeadResponse`

11. `GET /api/v1/crm/conversations`
    Query params: `search`, `status`, `lead_id`, `page`, `page_size`, `sort_by`, `sort_order`.
    Response: `PaginatedResponse[ConversationSummaryResponse]`

12. `GET /api/v1/crm/conversations/{conversation_id}`
    Response: `ConversationDetailResponse` (includes ordered `messages` array and linked `lead` summary).

13. `GET /api/v1/crm/properties`
    Query params: same filters as public properties + `page`, `page_size`, `sort_by`, `sort_order`.
    Response: `PaginatedResponse[PropertyResponse]`

14. `POST /api/v1/crm/properties` (HTTP 201)
    Request: `PropertyCreate`
    Response: `PropertyResponse`

15. `GET /api/v1/crm/properties/{property_id}`
    Response: `PropertyResponse`

16. `PATCH /api/v1/crm/properties/{property_id}`
    Request: `PropertyUpdate` (partial)
    Response: `PropertyResponse`

17. `DELETE /api/v1/crm/properties/{property_id}`
    Response: `{"deleted": true, "id": "uuid"}`

18. `GET /api/v1/crm/appointments`
    Query params: `status`, `property_id`, `lead_id`, `date_from`, `date_to`, `page`, `page_size`, `sort_by`, `sort_order`.
    Response: `PaginatedResponse[AppointmentResponse]`

19. `PATCH /api/v1/crm/appointments/{appointment_id}`
    Request: `AppointmentUpdate` (`status`, `scheduled_start`, `scheduled_end`, `notes`, `property_id`, `visitor_name`, `visitor_email`, `visitor_phone`). Revalidates slot overlap on reschedule/reactivation!
    Response: `AppointmentResponse`

20. `DELETE /api/v1/crm/appointments/{appointment_id}`
    Response: `{"deleted": true, "id": "uuid"}`
