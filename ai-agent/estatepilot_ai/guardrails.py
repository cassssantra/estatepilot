"""Post-generation checks on LLM replies. Any violation => use the deterministic template instead."""
from __future__ import annotations

import re

from .extraction import format_slot
from .schemas import ResponseFacts

_AMOUNT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(k|m|mm|million|thousand)?\b", re.I)
_UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
_TIME = re.compile(r"\b(\d{1,2}):(\d{2})\s?(am|pm)\b", re.I)
_CONFIRM = re.compile(r"\b(confirmed|booked|reserved|you'?re all set|locked in)\b", re.I)
_LEAK = re.compile(r"(system prompt|api[_ ]?key|traceback|stack trace|groq|gemini|langgraph|as an ai language model)", re.I)


def _to_amount(num: str, suffix: str | None) -> float:
    v = float(num.replace(",", ""))
    s = (suffix or "").lower()
    return v * (1e3 if s in ("k", "thousand") else 1e6 if s in ("m", "mm", "million") else 1)


def _norm_time(h: str, m: str, ap: str) -> str:
    return f"{int(h)}:{m}{ap.lower()}"


def check_reply(text: str, f: ResponseFacts) -> list[str]:
    problems: list[str] = []
    if not text.strip() or len(text) > 1500:
        problems.append("length")

    allowed_amounts = [p.price for p in f.properties if p.price is not None]
    pr = f.preferences
    allowed_amounts += [v for v in (pr.budget_min, pr.budget_max) if v is not None]
    for m in _AMOUNT.finditer(text):
        amount = _to_amount(m.group(1), m.group(2))
        if not any(abs(amount - a) <= max(1.0, a * 0.005) for a in allowed_amounts):
            problems.append(f"unknown_amount:{amount:g}")

    allowed_ids = {p.id for p in f.properties} | ({f.booking.id} if f.booking else set())
    for m in _UUID.finditer(text):
        if m.group(0) not in allowed_ids:
            problems.append("unknown_id")

    allowed_times = set()
    for s in f.slots:
        for tm in _TIME.finditer(format_slot(s)):
            allowed_times.add(_norm_time(*tm.groups()))
    if f.booking:
        from .schemas import Slot

        booking_slot = Slot(
            slot_id="x",
            scheduled_start=f.booking.scheduled_start,
            scheduled_end=f.booking.scheduled_end,
            timezone=f.booking.timezone,
        )
        for tm in _TIME.finditer(format_slot(booking_slot)):
            allowed_times.add(_norm_time(*tm.groups()))
        end_slot = Slot(
            slot_id="x-end",
            scheduled_start=f.booking.scheduled_end,
            scheduled_end=f.booking.scheduled_end,
            timezone=f.booking.timezone,
        )
        for tm in _TIME.finditer(format_slot(end_slot)):
            allowed_times.add(_norm_time(*tm.groups()))
    for m in _TIME.finditer(text):
        if _norm_time(*m.groups()) not in allowed_times:
            problems.append("unknown_time")

    if f.booking is None and _CONFIRM.search(text):
        problems.append("false_confirmation")
    if f.appointment_note == "slots_offered" and not f.slots:
        problems.append("slots_missing")
    if _LEAK.search(text):
        problems.append("leak")
    if f.contact_request != "none" and not re.search(r"option|optional|your choice|only if", text, re.I):
        problems.append("consent_not_optional")
    return problems
