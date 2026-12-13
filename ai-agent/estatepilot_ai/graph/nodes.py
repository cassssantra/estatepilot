"""Graph nodes. Each node does one job; none of them is allowed to invent facts."""
from __future__ import annotations

import json
import logging

from ..config import Settings
from ..errors import ConversationNotFoundError
from ..extraction import (
    detect_consent, extract_contact, heuristic_analyze, match_slot_selection, now_utc, reconcile, resolve_property,
)
from ..gateway import BackendGateway
from ..guardrails import check_reply
from ..prompts import ANALYZE_SYSTEM, COMPOSE_SYSTEM
from ..providers import AllProvidersFailedError, LLMMessage
from ..providers.router import LLMClient
from ..schemas import (
    AssistantMemory,Preferences,BookingRequest, ChatMessage, Intent, LeadScoreInput, MessageAnalysis, PersistRequest,
    PropertyRef, ResponseFacts, SearchCriteria, SlotQuery, normalize_property_type, normalize_timeline,
)
from ..templates import SAFE_FALLBACK, render_reply
from .state import AssistantState

log = logging.getLogger("estatepilot_ai.graph")


class AssistantNodes:
    def __init__(self, gateway: BackendGateway, llm: LLMClient | None, settings: Settings):
        self.gateway = gateway
        self.llm = llm
        self.settings = settings

    # ------------------------------------------------------------------ 1
    async def load_conversation(self, state: AssistantState) -> dict:
        req = state["request"]
        history: list[ChatMessage] = []
        memory = AssistantMemory()
        lead_id = req.lead_id
        lead = req.lead

        # Agent 1 owns persisted conversation state. Prefer its stored snapshot
        # over the partial inline fields sent with each chat request.
        snapshot = None
        if req.conversation_id:
            try:
                snapshot = await self.gateway.load_conversation(req.conversation_id)
            except ConversationNotFoundError:
                raise
            except Exception as exc:
                log.warning("conversation snapshot unavailable; using inline context: %s", type(exc).__name__)

        if snapshot is not None:
            # Agent 1 passes history without the current message. Keep that copy
            # to avoid analyzing the current visitor message twice.
            source_history = req.history if req.history is not None else snapshot.messages
            history = [m for m in source_history if m.role in ("user", "assistant")]
            lead_id = snapshot.lead_id or lead_id
            lead = snapshot.lead or lead
            if snapshot.memory:
                try:
                    memory = AssistantMemory.model_validate(snapshot.memory)
                except Exception:
                    log.exception("stored assistant memory invalid; rebuilding from qualification fields")
                    memory = self._memory_from_fields(req.extracted_fields, history)
            else:
                memory = self._memory_from_fields(req.extracted_fields, history)
        else:
            history = [m for m in (req.history or []) if m.role in ("user", "assistant")]
            memory = self._memory_from_fields(req.extracted_fields, history)

        memory.flags.user_message_count = max(
            memory.flags.user_message_count,
            sum(1 for m in history if m.role == "user"),
        )
        return {
            "conversation_id": req.conversation_id,
            "lead_id": lead_id,
            "lead": lead,
            "history": history[-self.settings.max_history_messages :],
            "memory": memory,
            "prior_preferences": memory.preferences.model_copy(deep=True),
            "first_turn": not history,
            "tool_trace": [{"node": "load_conversation", "messages": len(history), "snapshot_loaded": snapshot is not None}],
        }

    @staticmethod
    def _memory_from_fields(raw_fields: dict | None, history: list[ChatMessage]) -> AssistantMemory:
        memory = AssistantMemory()
        if isinstance(raw_fields, dict):
            try:
                if isinstance(raw_fields.get("assistant_memory"), dict):
                    memory = AssistantMemory.model_validate(raw_fields["assistant_memory"])
                elif "preferences" in raw_fields:
                    memory = AssistantMemory.model_validate(raw_fields)
                else:
                    preferences = {
                        "lead_intent": raw_fields.get("intent", raw_fields.get("lead_intent", "unknown")),
                        "budget_min": raw_fields.get("budget_min"),
                        "budget_max": raw_fields.get("budget_max"),
                        "location": raw_fields.get("preferred_location", raw_fields.get("location")),
                        "property_type": raw_fields.get("property_type"),
                        "bedrooms": raw_fields.get("bedrooms"),
                        "bathrooms": raw_fields.get("bathrooms"),
                        "timeline": raw_fields.get("timeline"),
                        "must_haves": raw_fields.get("requirements", raw_fields.get("must_haves", [])),
                    }
                    memory.preferences = Preferences.model_validate(preferences)
                    for field in ("name", "email", "phone"):
                        if raw_fields.get(field):
                            setattr(memory.contact, field, raw_fields[field])
                    if isinstance(raw_fields.get("follow_up_consent"), bool):
                        memory.contact.follow_up_consent = raw_fields["follow_up_consent"]
            except Exception:
                log.exception("Could not map backend fields into Agent 2 memory")

        for msg in reversed(history):
            if msg.role == "assistant" and msg.recommended_property_ids:
                memory.flags.search_done = True
                memory.flags.last_recommendations = [
                    PropertyRef(id=pid, title=pid) for pid in msg.recommended_property_ids
                ]
                break
        return memory

    # ------------------------------------------------------------------ 2
    async def analyze_message(self, state: AssistantState) -> dict:
        text = state["request"].message
        memory = state["memory"]
        heur = heuristic_analyze(text, memory.preferences)
        if self.llm is None:
            return {"analysis": heur, "llm_available": False, "degraded": True}
        payload = {
            "known_preferences": memory.preferences.model_dump(exclude_none=True),
            "recent_messages": [{"role": m.role, "content": m.content[:500]} for m in state["history"][-6:]],
            "latest_message": text,
        }
        msgs = [LLMMessage("system", ANALYZE_SYSTEM), LLMMessage("user", json.dumps(payload, default=str))]
        try:
            analysis, provider = await self.llm.generate_model(msgs, MessageAnalysis, max_tokens=900)
            return {
                "analysis": reconcile(analysis, heur),
                "llm_available": True,
                "tool_trace": [{"node": "analyze_message", "provider": provider}],
            }
        except AllProvidersFailedError as exc:
            log.error("analysis fell back to heuristics: %s", exc)
            return {"analysis": heur, "llm_available": False, "degraded": True,
                    "tool_trace": [{"node": "analyze_message", "fallback": "heuristic", "attempts": exc.attempts}]}

    # ------------------------------------------------------------------ 3
    async def update_state(self, state: AssistantState) -> dict:
        req, analysis = state["request"], state["analysis"]
        memory = state["memory"].model_copy(deep=True)
        flags, contact = memory.flags, memory.contact
        flags.user_message_count += 1

        # contact + consent: deterministic only
        found = extract_contact(req.message)
        contact_received = found.has_details()
        for field in ("name", "email", "phone"):
            if getattr(found, field):
                setattr(contact, field, getattr(found, field))
        consent = detect_consent(req.message, flags.awaiting_consent)
        consent_change = None
        if consent is not None and consent != contact.follow_up_consent:
            contact.follow_up_consent = consent
            consent_change = "granted" if consent else "declined"
        flags.awaiting_consent = False

        # slot selection (only against slots we actually offered)
        selected = None
        if flags.appointment_stage == "slots_offered":
            if req.selected_slot_id:
                selected = next((s for s in flags.offered_slots if s.slot_id == req.selected_slot_id), None)
            if selected is None:
                selected = match_slot_selection(req.message, flags.offered_slots)

        intent = analysis.intent
        if selected is not None:
            intent = Intent.APPOINTMENT
        if flags.appointment_stage == "slots_offered" and selected is None and intent != Intent.APPOINTMENT:
            flags.appointment_stage, flags.offered_slots = "none", []  # visitor moved on; offered slots are stale

        # preferences
        prefs = analysis.preferences.model_copy(deep=True)
        if intent in (Intent.BUY, Intent.RENT, Intent.SELL):
            prefs.lead_intent = intent.value
        memory.preferences = memory.preferences.merged_with(prefs)

        # which property is the visitor talking about?
        focus = req.property_id or resolve_property(req.message, flags.last_recommendations)
        if focus:
            flags.focus_property_id = focus

        return {
            "memory": memory, "turn_intent": intent, "selected_slot": selected, "consent_change": consent_change,
            "contact_received": contact_received,
            "tool_trace": [{"node": "update_state", "intent": intent.value, "slot_selected": bool(selected)}],
        }

    # ------------------------------------------------------------------ 4
    async def score_lead(self, state: AssistantState) -> dict:
        memory = state["memory"]
        p, c, f = memory.preferences, memory.contact, memory.flags
        if not (p.lead_intent != "unknown" or p.has_search_criteria() or c.has_details() or p.timeline):
            return {"lead": None}  # nothing to qualify yet: don't create a lead for a bare "hi"
        data = LeadScoreInput(
            lead_id=state.get("lead_id"), conversation_id=state.get("conversation_id"),
            intent=p.lead_intent, budget_min=p.budget_min, budget_max=p.budget_max,
            preferred_location=p.location, property_type=p.property_type, bedrooms=p.bedrooms,
            timeline=p.timeline, requirements=p.must_haves, name=c.name, email=c.email, phone=c.phone,
            follow_up_consent=c.follow_up_consent is True, user_message_count=f.user_message_count,
        )
        try:
            lead = await self.gateway.refresh_lead_score(data)  # deterministic backend scoring
        except Exception as exc:
            log.error("lead scoring failed: %s", type(exc).__name__)
            return {"lead": state.get("lead"), "degraded": True, "tool_trace": [{"node": "score_lead", "error": type(exc).__name__}]}
        if lead is None:
            return {"lead": state.get("lead"), "tool_trace": [{"node": "score_lead", "deferred": True}]}
        return {"lead": lead, "lead_id": lead.lead_id or state.get("lead_id"),
                "tool_trace": [{"node": "score_lead", "score": lead.score, "category": lead.category}]}

    # ------------------------------------------------------------------ routing
    def route(self, state: AssistantState) -> str:
        if state["turn_intent"] == Intent.APPOINTMENT:
            return "appointment"
        memory, analysis = state["memory"], state["analysis"]
        p = memory.preferences
        if p.lead_intent in ("buy", "rent") and p.has_search_criteria():
            changed = p.criteria_key() != state["prior_preferences"].criteria_key()
            if changed or analysis.wants_properties or not memory.flags.search_done:
                return "search"
        return "plan"

    # ------------------------------------------------------------------ 5a
    async def search_properties(self, state: AssistantState) -> dict:
        memory = state["memory"].model_copy(deep=True)
        p = memory.preferences
        criteria = SearchCriteria(
            intent=p.lead_intent if p.lead_intent in ("buy", "rent") else "unknown",
            budget_min=p.budget_min, budget_max=p.budget_max, location=p.location, property_type=p.property_type,
            bedrooms=p.bedrooms, bathrooms=p.bathrooms, must_haves=p.must_haves, limit=self.settings.max_recommendations,
        )
        try:
            result = await self.gateway.search_properties(criteria)
        except Exception as exc:
            log.error("property search failed: %s", type(exc).__name__)
            return {"search_error": True, "search_performed": False, "recommendations": [], "degraded": True,
                    "tool_trace": [{"node": "search_properties", "error": type(exc).__name__}]}
        ok = self.settings.available_statuses
        props = [x for x in result.properties if x.status is None or x.status.lower() in ok][: self.settings.max_recommendations]
        memory.flags.search_done = True
        memory.flags.last_recommendations = [PropertyRef(id=x.id, title=x.title) for x in props]
        if len(props) == 1:
            memory.flags.focus_property_id = props[0].id
        return {"memory": memory, "recommendations": props, "search_performed": True, "search_error": False,
                "tool_trace": [{"node": "search_properties", "returned": len(result.properties), "shown": len(props)}]}

    # ------------------------------------------------------------------ 5b
    async def appointment(self, state: AssistantState) -> dict:
        memory = state["memory"].model_copy(deep=True)
        flags = memory.flags
        selected = state.get("selected_slot")
        trace = {"node": "appointment"}

        if selected is not None:
            req = BookingRequest(
                conversation_id=state.get("conversation_id"), lead_id=state.get("lead_id"),
                property_id=selected.property_id or flags.focus_property_id,
                slot_id=selected.slot_id,
                scheduled_start=selected.scheduled_start,
                scheduled_end=selected.scheduled_end,
                visitor_name=memory.contact.name, visitor_email=memory.contact.email, visitor_phone=memory.contact.phone,
                follow_up_consent=memory.contact.follow_up_consent is True,
            )
            try:
                result = await self.gateway.book_appointment(req)
            except Exception as exc:
                log.error("booking call failed: %s", type(exc).__name__)
                return {"booking": None, "appointment_note": "booking_error", "slots": [], "degraded": True,
                        "tool_trace": [{**trace, "error": type(exc).__name__}]}
            if result.status == "confirmed" and result.appointment is not None:
                if selected.timezone and not result.appointment.timezone:
                    result.appointment.timezone = selected.timezone
                flags.appointment_stage, flags.offered_slots = "none", []
                return {"memory": memory, "booking": result, "appointment_note": None, "slots": [],
                        "tool_trace": [{**trace, "booking": "confirmed"}]}
            if result.status == "conflict":
                fresh = await self._fetch_slots(flags.focus_property_id)
                flags.offered_slots = fresh
                flags.appointment_stage = "slots_offered" if fresh else "none"
                return {"memory": memory, "booking": None, "appointment_note": "conflict", "slots": fresh,
                        "tool_trace": [{**trace, "booking": "conflict"}]}
            return {"booking": None, "appointment_note": "booking_error", "slots": [],
                    "tool_trace": [{**trace, "booking": "error"}]}

        # -- no slot chosen: work out the property, then offer REAL slots
        refs = flags.last_recommendations
        if flags.focus_property_id is None and len(refs) == 1:
            flags.focus_property_id = refs[0].id
        if flags.focus_property_id is None and len(refs) >= 2:
            return {"memory": memory, "appointment_note": "need_property_choice", "slots": [],
                    "tool_trace": [{**trace, "need_property_choice": True}]}
        title = None
        if flags.focus_property_id:
            try:
                detail = await self.gateway.get_property_details(flags.focus_property_id)
            except Exception as exc:
                log.error("property detail failed: %s", type(exc).__name__)
                return {"appointment_note": "booking_error", "slots": [], "degraded": True,
                        "tool_trace": [{**trace, "error": type(exc).__name__}]}
            if detail is None or (detail.status and detail.status.lower() not in self.settings.available_statuses):
                flags.focus_property_id = None
                return {"memory": memory, "appointment_note": "property_unavailable", "slots": [],
                        "tool_trace": [{**trace, "property": "unavailable"}]}
            title = detail.title
        slots = await self._fetch_slots(flags.focus_property_id)
        flags.offered_slots = slots
        flags.appointment_stage = "slots_offered" if slots else "none"
        note = "slots_offered" if slots else "no_slots"
        return {"memory": memory, "slots": slots, "appointment_note": note, "focus_property_title": title,
                "tool_trace": [{**trace, "slots": len(slots)}]}

    async def _fetch_slots(self, property_id: str | None):
        try:
            slots = await self.gateway.get_available_slots(
                SlotQuery(property_id=property_id, days_ahead=self.settings.slot_lookahead_days, limit=self.settings.max_slots_offered))
        except Exception as exc:
            log.error("slot lookup failed: %s", type(exc).__name__)
            return []
        return list(slots)[: self.settings.max_slots_offered]

    # ------------------------------------------------------------------ 6
    async def plan_response(self, state: AssistantState) -> dict:
        memory = state["memory"].model_copy(deep=True)
        p, c, f = memory.preferences, memory.contact, memory.flags
        intent = state["turn_intent"]
        booking = state.get("booking")
        confirmed = booking is not None and booking.status == "confirmed"
        slots = state.get("slots") or []

        # missing critical qualification info (most useful first)
        questions: list[str] = []
        if p.lead_intent == "unknown":
            questions.append("intent")
        elif p.lead_intent in ("buy", "rent"):
            if not p.location:
                questions.append("location")
            if p.budget_max is None and p.budget_min is None:
                questions.append("budget")
            if p.bedrooms is None and not p.property_type:
                questions.append("bedrooms_or_type")
            if not p.timeline:
                questions.append("timeline")
        elif p.lead_intent == "sell":
            if not p.location:
                questions.append("location")
            if not p.property_type:
                questions.append("property_type")
            if not p.timeline:
                questions.append("timeline")
        # don't pile questions on top of a slot list / booking flow
        if slots or confirmed or state.get("appointment_note") in ("need_property_choice", "property_unavailable"):
            questions = []
        if state.get("search_performed") and not state.get("recommendations"):
            questions = []  # no-match: the only question is "what should we adjust?"
        if intent == Intent.UNKNOWN and not state["first_turn"]:
            questions = questions[:1]
        questions = questions[:2]

        # optional contact / separate consent request
        request = "none"
        lead = state.get("lead")
        no_match = state.get("search_performed", False) and not (state.get("recommendations") or [])
        if c.follow_up_consent is None and not slots and not no_match and not state.get("search_error"):
            if c.has_details() and not f.consent_asked:
                request = "consent_only"
            elif not c.has_details() and not f.contact_asked and p.lead_intent != "unknown" and (
                confirmed or (lead is not None and lead.category in ("Warm", "Hot")) or f.user_message_count >= 4
            ):
                request = "contact_and_consent" if (confirmed or not questions) else "none"
        if request != "none":
            f.consent_asked = True
            f.contact_asked = True
            f.awaiting_consent = True

        recs = state.get("recommendations") or []
        refs_for_choice = []
        if state.get("appointment_note") == "need_property_choice":
            from ..schemas import PropertySummary
            refs_for_choice = [PropertySummary(id=r.id, title=r.title) for r in f.last_recommendations]
        facts = ResponseFacts(
            first_turn=state["first_turn"], turn_intent=intent.value, lead_intent=p.lead_intent, preferences=p,
            search_performed=state.get("search_performed", False), search_error=state.get("search_error", False),
            properties=recs or refs_for_choice,
            no_match=state.get("search_performed", False) and not recs,
            appointment_note=state.get("appointment_note"), slots=slots,
            booking=booking.appointment if confirmed else None,
            focus_property_title=state.get("focus_property_title"),
            questions=questions, contact_request=request, consent_change=state.get("consent_change"),
            contact_received=state.get("contact_received", False), follow_up_consent=c.follow_up_consent,
        )
        return {"memory": memory, "facts": facts, "tool_trace": [{"node": "plan_response", "questions": questions, "contact_request": request}]}

    # ------------------------------------------------------------------ 7
    async def compose_response(self, state: AssistantState) -> dict:
        facts = state["facts"]
        fallback = render_reply(facts)
        if self.llm is None or not state.get("llm_available"):
            return {"assistant_message": fallback}
        payload = {"FACTS": facts.model_dump(mode="json", exclude_none=True, exclude={"properties": {"__all__": {"image_urls", "description", "address"}}}),
                   "visitor_message": state["request"].message}
        msgs = [LLMMessage("system", COMPOSE_SYSTEM), LLMMessage("user", json.dumps(payload, default=str))]
        try:
            result = await self.llm.generate_text(msgs, temperature=0.4, max_tokens=350)
        except AllProvidersFailedError as exc:
            log.error("compose fell back to template: %s", exc)
            return {"assistant_message": fallback, "degraded": True}
        text = result.text.strip()
        problems = check_reply(text, facts)
        if problems:
            log.warning("LLM reply rejected by guardrails: %s", problems)
            return {"assistant_message": fallback, "tool_trace": [{"node": "compose_response", "rejected": problems}]}
        return {"assistant_message": text}

    # ------------------------------------------------------------------ 8
    async def persist(self, state: AssistantState) -> dict:
        req, memory = state["request"], state["memory"]
        p = memory.preferences
        now = now_utc()
        payload = PersistRequest(
            conversation_id=state.get("conversation_id"), lead_id=state.get("lead_id"),
            new_messages=[ChatMessage(role="user", content=req.message, timestamp=now),
                          ChatMessage(role="assistant", content=state["assistant_message"], timestamp=now)],
            memory=memory.model_dump(mode="json"),
            qualification={
                "intent": p.lead_intent, "budget_min": p.budget_min, "budget_max": p.budget_max,
                "preferred_location": p.location,
                "property_type": normalize_property_type(p.property_type) or p.property_type,
                "bedrooms": p.bedrooms,
                "bathrooms": p.bathrooms,
                "timeline": normalize_timeline(p.timeline) or p.timeline,
                "requirements": p.must_haves,
            },
        )
        try:
            res = await self.gateway.persist_conversation(payload)
        except Exception as exc:
            log.error("persist failed: %s", type(exc).__name__)
            return {"persisted": False, "degraded": True, "tool_trace": [{"node": "persist", "error": type(exc).__name__}]}
        return {
            "conversation_id": res.conversation_id or state.get("conversation_id"),
            "lead_id": res.lead_id or state.get("lead_id"),
            "persisted": True,
        }

