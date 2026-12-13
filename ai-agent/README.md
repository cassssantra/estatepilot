# EstatePilot AI: LangGraph assistant module (Agent 2)

Conversational real-estate sales assistant for the fictional Skyline Realty demo. It qualifies visitors,
recommends **only backend-returned demo listings**, delegates lead scoring to the backend, and drives
appointment booking through backend slot/booking endpoints. It supports both direct library usage
(`AssistantService`) and HTTP microservice delegation via Agent 1's `AI_AGENT_URL` (`uvicorn estatepilot_ai.api:app`).
See `docs/HANDOFF.md` and `docs/MISMATCH_RESOLUTION_REPORT.md` for the contract alignment details.

## Install & test
```bash
python -m venv .venv && source .venv/bin/activate   # Python 3.11+
pip install -r requirements-dev.txt
pytest                                              # 43 tests, no network, LLMs mocked
python scripts/run_sample_flows.py                  # offline demo with in-memory fake backend
uvicorn estatepilot_ai.api:app --port 8001          # run AI_AGENT_URL service
```
Copy `.env.example` to `.env` (never commit it) and set `GROQ_*` / `GEMINI_*`. Provider is built only when
**both** its key and model ID are set. With neither, the assistant runs in deterministic offline mode.

## Graph
```
START → load_conversation → analyze_message → update_state → score_lead ─┬→ appointment ────┐
                                                                         ├→ search_properties ┤→ plan_response → compose_response → persist → END
                                                                         └────────────────────┘
```
| Node | Job |
|---|---|
| load_conversation | Load history + stored memory via gateway (trimmed to `AI_MAX_HISTORY_MESSAGES`) |
| analyze_message | LLM → `MessageAnalysis` (intent + preferences), JSON-repaired, regex-reconciled for numbers; regex fallback |
| update_state | Merge preferences; **deterministic** contact, consent and slot-selection parsing |
| score_lead | `gateway.refresh_lead_score(...)`: backend score only |
| search_properties | `gateway.search_properties(...)`; drops non-available statuses |
| appointment | Check property status → real slots → book selected slot → handle conflict |
| plan_response | Missing-info questions (max 2), optional contact/consent request, build `ResponseFacts` |
| compose_response | LLM writes from facts, **guardrails** verify, else deterministic template |
| persist | `gateway.persist_conversation(...)` (messages + memory + qualification) |

Tool traces (`tool_trace`) stay inside graph state/logs and are never returned to visitors.

## Safety rules, where enforced
| Rule | Enforcement |
|---|---|
| No invented properties/prices/times/ids | Facts come from tool results; `guardrails.check_reply` rejects anything else |
| No booking claims before persistence | Confirmation text built only from `BookingResult(status="confirmed")`; guardrail blocks "confirmed/booked" otherwise |
| Contact ≠ consent | `detect_consent` is regex-only, accepts a bare "yes" only right after we asked; passes `follow_up_consent=False` otherwise |
| No LLM-guessed scores | Score is whatever `refresh_lead_score` returns |
| Slots/availability | Only backend slots; picks matched against offered slots; property status re-checked |
| No match | Says no matching demo listing; asks which criterion to change |
| Provider failure | Groq → Gemini → regex + templates; `degraded=true`; state still persisted |
| Secrets | Keys only from env; errors are sanitised (`ProviderError` carries kind/status only); `repr` hides keys |
| Prompt injection | Visitor text is passed as JSON data; extraction schema is validated; consent/contact/slots never depend on the LLM |

## Layout
`estatepilot_ai/` (service, api, graph/, providers/, extraction, guardrails, templates, gateway Protocol, schemas,
adapters/agent1_adapter.py, testing.py **test doubles only**) · `tests/` · `sample_flows/` · `scripts/` · `docs/`

## Notes
* `adapters/agent1_adapter.py` (`Agent1Gateway`) is wired to Agent 1's finalized `/api/v1/...` REST contract (`BACKEND_API_URL`) and also supports optional in-process `services`.
* `estatepilot_ai/api.py` exposes `POST /api/v1/chat/message` (plus `/chat` and `/`) and `GET /health` for Agent 1's `AI_AGENT_URL` delegation (backend delegation timeout defaults to `AI_AGENT_TIMEOUT_SECONDS=50`).
* `sample_flows/sample_conversations_offline.txt` was produced in offline mode with the fake backend (templated replies, constant fake score), not live LLM output. Real LLM replies will read more naturally.
* Offline regex extraction is deliberately simple (e.g. bare "Brickell" without "in" is missed); the LLM path handles those.
* Live Groq/Gemini calls were not exercised here (no keys/network); HTTP layers are tested with mocked transports. Verify model IDs in `.env.example` against your provider consoles.
* No legal, mortgage or financial advice is given; the prompt forbids it and the assistant has no tools for it.
