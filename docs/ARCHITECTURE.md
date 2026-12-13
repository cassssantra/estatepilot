# Architecture and integration notes

## Runtime boundaries
- Backend owns data, validation, deterministic business rules, transactions and REST contract.
- AI service is a conversational orchestration layer. Its `Agent1Gateway` calls backend endpoints.
- Customer web and CRM web are independent Vite applications sharing one API.
- Frontend adapters isolate wire schemas from UI view models.

## Local ports
| Service | Port |
|---|---:|
| Backend | 8000 |
| AI service | 8001 |
| Customer web | 5173 |
| CRM web | 5174 |

## Chat request path
1. Customer sends `conversation_id` and `message` to backend `POST /api/v1/chat/message`.
2. Backend delegates to AI service when `AI_AGENT_URL` is configured.
3. LangGraph uses Agent1Gateway to read conversation state, search backend inventory, refresh existing lead score and access real viewing slots.
4. Backend remains persistence/scoring authority. AI response is returned using the shared chat contract.
5. If AI service is not configured or unavailable, backend deterministic fallback behavior remains available.

## Contract alignment
The shared integration contract and backend `CONTRACT_HANDOFF.md` govern exact field names and response envelopes. Frontend adapters should be updated if the backend contract changes; do not silently rename backend fields.
