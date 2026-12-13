"""Deterministic extraction helpers.

Used (a) as the fallback when no LLM is available, (b) to cross-check LLM numbers,
and (c) as the ONLY source for contact details, consent and slot selection, which
must never depend on an LLM guess.
"""
from __future__ import annotations

import re
from datetime import datetime

from .schemas import ContactInfo, Intent, MessageAnalysis, Preferences, PropertyRef, Slot

# ----------------------------------------------------------------------- money
_MONEY = r"(\$)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k|mm|m|million|thousand)?\b"
_MAX_RE = re.compile(
    r"(?:under|below|up to|upto|max(?:imum)?(?: of)?|less than|no more than|not more than|budget(?: is| of| to| at)?(?: around| about| up to)?)\s*" + _MONEY,
    re.I,
)
_MIN_RE = re.compile(r"(?:over|above|at least|minimum(?: of)?|more than|starting at|from)\s*" + _MONEY, re.I)
_RANGE_RE = re.compile(r"between\s*" + _MONEY + r"\s*(?:and|to|-)\s*" + _MONEY, re.I)


def _amount(dollar: str | None, num: str, suffix: str | None) -> float | None:
    value = float(num.replace(",", ""))
    s = (suffix or "").lower()
    if s in ("k", "thousand"):
        value *= 1_000
    elif s in ("m", "mm", "million"):
        value *= 1_000_000
    if not (dollar or s) and value < 1000:  # "under 2 bedrooms" is not a budget
        return None
    return value


def parse_budget(text: str) -> tuple[float | None, float | None]:
    m = _RANGE_RE.search(text)
    if m:
        d1, n1, s1, d2, n2, s2 = m.groups()
        if not s1 and s2 and float(n1.replace(",", "")) < 1000:
            s1 = s2  # "between 500 and 800k"
        lo, hi = _amount(d1, n1, s1), _amount(d2, n2, s2)
        if lo is not None and hi is not None:
            return min(lo, hi), max(lo, hi)
    lo = hi = None
    m = _MAX_RE.search(text)
    if m:
        hi = _amount(*m.groups())
    m = _MIN_RE.search(text)
    if m and (hi is None or m.start() != _MAX_RE.search(text).start()):
        lo = _amount(*m.groups())
    if lo is not None and hi is not None and lo > hi:
        lo = None
    return lo, hi


# ------------------------------------------------------------- other criteria
_NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
_BED_RE = re.compile(r"\b(\d+|one|two|three|four|five|six)\s*[- ]?(?:bed(?:room)?s?|br|bd)\b", re.I)
_BATH_RE = re.compile(r"\b(\d+(?:\.\d+)?|one|two|three|four)\s*[- ]?(?:bath(?:room)?s?|ba)\b", re.I)
_TYPES = {
    "condominium": "condo", "condo": "condo", "apartment": "apartment", "flat": "apartment",
    "townhouse": "townhouse", "townhome": "townhouse", "penthouse": "penthouse", "villa": "villa",
    "single-family": "single_family", "single family": "single_family", "single_family": "single_family",
    "house": "single_family", "commercial": "commercial", "office": "commercial", "retail": "commercial",
    "loft": "loft",
}
_AMENITIES = [
    "pool", "ocean view", "bay view", "waterfront", "balcony", "gym", "parking", "garage",
    "pet-friendly", "pets", "furnished", "rooftop", "doorman", "gated", "beach access", "view",
]
_LOC_RE = re.compile(r"\b(?:[Ii]n|near|around|close to)\s+(?:the\s+)?([A-Z][\w.\-']+(?:\s+[A-Z][\w.\-']+){0,2})")
_NOT_PLACES = {"January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "I", "It"}
_TIMELINE_RES = [
    re.compile(r"\b(asap|as soon as possible|immediately|right away)\b", re.I),
    re.compile(r"\b(?:this|next) (?:week|month|year|quarter|summer|winter|spring|fall)\b", re.I),
    re.compile(r"\b(?:(?:within|in|after|over the next|in the next|for the next)\s+)?(?:\d+|a|one|two|couple|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+(?:days?|weeks?|months?|years?)\b", re.I),
    re.compile(r"\bby\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b", re.I),
    re.compile(r"\b(?:just browsing|just looking|no rush|not in a hurry|not sure when|exploring)\b", re.I),
]


def _num(token: str) -> float:
    t = token.lower()
    return float(_NUMWORDS[t]) if t in _NUMWORDS else float(t)


def parse_criteria(text: str) -> Preferences:
    prefs = Preferences()
    lo, hi = parse_budget(text)
    prefs.budget_min, prefs.budget_max = lo, hi
    if m := _BED_RE.search(text):
        prefs.bedrooms = int(_num(m.group(1)))
    elif re.search(r"\bstudio\b", text, re.I):
        prefs.bedrooms = 0
    if m := _BATH_RE.search(text):
        prefs.bathrooms = _num(m.group(1))
    low = text.lower()
    for key, norm in _TYPES.items():
        if re.search(rf"\b{re.escape(key)}s?\b", low) and "open house" not in low:
            prefs.property_type = norm
            break
    prefs.must_haves = [a for a in _AMENITIES if re.search(rf"\b{re.escape(a)}\b", low)]
    if "view" in prefs.must_haves and any(v in prefs.must_haves for v in ("ocean view", "bay view")):
        prefs.must_haves.remove("view")
    for m in _LOC_RE.finditer(text):
        place = m.group(1).strip()
        if place.split()[0] not in _NOT_PLACES:
            prefs.location = place
            break
    for rx in _TIMELINE_RES:
        if m := rx.search(text):
            prefs.timeline = m.group(0).lower()
            break
    return prefs


# --------------------------------------------------------------------- intent
_APPT = re.compile(r"\b(book|schedule|appointment|viewing|view it|visit|tour|showing|see (?:it|the|this|that) in person|available (?:times|slots)|reserve (?:a )?(?:slot|time))\b", re.I)
_SELL = re.compile(r"\b(sell|selling|list my|valuation|my (?:home|house|condo|apartment) (?:on|to) the market)\b", re.I)
_RENT = re.compile(r"\b(rent|renting|rental|lease|leasing)\b", re.I)
_BUY = re.compile(r"\b(buy|buying|purchase|purchasing|looking for|interested in|invest(?:ing|ment)?)\b", re.I)
_SHOW = re.compile(r"\b(show|see|list|options|listings|properties|what do you have|what's available|anything)\b", re.I)


def detect_intent(text: str, prior_lead_intent: str = "unknown") -> Intent:
    if _APPT.search(text):
        return Intent.APPOINTMENT
    if _SELL.search(text):
        return Intent.SELL
    if _RENT.search(text):
        return Intent.RENT
    if _BUY.search(text):
        return Intent.BUY
    return Intent.GENERAL if prior_lead_intent != "unknown" else Intent.UNKNOWN


def heuristic_analyze(text: str, prior: Preferences | None = None) -> MessageAnalysis:
    prior_intent = prior.lead_intent if prior else "unknown"
    intent = detect_intent(text, prior_intent)
    prefs = parse_criteria(text)
    if intent in (Intent.BUY, Intent.RENT, Intent.SELL):
        prefs.lead_intent = intent.value
    return MessageAnalysis(intent=intent, preferences=prefs, wants_properties=bool(_SHOW.search(text)))


def reconcile(
    llm: MessageAnalysis,
    heur: MessageAnalysis,
) -> MessageAnalysis:
    """
    Keep LLM as the primary extractor.
    Use deterministic extraction to validate and correct
    fields when it has explicitly detected a value.
    """
    merged = llm.model_copy(deep=True)

    heuristic_preferences = heur.preferences
    llm_preferences = merged.preferences

    fields = (
        "budget_min",
        "budget_max",
        "bedrooms",
        "bathrooms",
        "location",
        "property_type",
        "timeline",
    )

    for field in fields:
        heuristic_value = getattr(
            heuristic_preferences,
            field,
        )

        if heuristic_value is not None:
            setattr(
                llm_preferences,
                field,
                heuristic_value,
            )

    if heuristic_preferences.must_haves:
        llm_preferences.must_haves = (
            heuristic_preferences.must_haves
        )

    if heur.intent != Intent.UNKNOWN:
        merged.intent = heur.intent

    return merged


# ------------------------------------------------- contact + consent (no LLM!)
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<!\d)(\+?\d[\d\s().\-]{7,17}\d)(?!\d)")
_NAME = re.compile(r"\b(?:my name is|name's|this is)\s+([A-Za-z][A-Za-z'\-]+(?:\s+[A-Za-z][A-Za-z'\-]+)?)", re.I)


def extract_contact(text: str) -> ContactInfo:
    info = ContactInfo()
    if m := _EMAIL.search(text):
        info.email = m.group(0)
    scrubbed = _EMAIL.sub(" ", text)
    for m in _PHONE.finditer(scrubbed):
        if len(re.sub(r"\D", "", m.group(1))) >= 8:
            info.phone = m.group(1).strip()
            break
    if m := _NAME.search(text):
        info.name = m.group(1).strip().title()
    return info


_DECLINE = re.compile(
    r"\b(no thanks|no thank you|not now|don'?t (?:contact|call|email|text)|do not (?:contact|call|email|text)|"
    r"no follow[- ]?ups?|please don'?t|rather not|not comfortable|i decline|opt out)\b", re.I)
_EXPLICIT_YES = re.compile(
    r"\b(you (?:can|may) (?:contact|call|email|text|reach)|feel free to (?:contact|call|email|text|reach)|"
    r"(?:please|go ahead and) (?:contact|call|email|text|follow up)|i consent|i agree to be contacted|"
    r"(?:it'?s |that'?s )?(?:ok|okay|fine) (?:for you |for them |for the team |for your team )?to (?:contact|call|email|text|follow up))\b", re.I)
_SHORT_YES = re.compile(r"^\s*(yes|yeah|yep|yup|sure|ok|okay|please do|that'?s fine|sounds good|of course)\b", re.I)


def detect_consent(text: str, awaiting: bool) -> bool | None:
    """True/False only on an explicit statement. Sharing an email or phone is NEVER consent."""
    if _DECLINE.search(text):
        return False
    if _EXPLICIT_YES.search(text):
        return True
    if awaiting and _SHORT_YES.search(text):
        return True
    return None


# ------------------------------------------------------------- slot selection
_ORDINALS = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "fifth": 5, "5th": 5}
_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)", re.I)
_BARE_NUM = re.compile(r"^\s*(?:option|slot|number|no\.?|#)?\s*#?(\d)\s*[.!)]?\s*$", re.I)
_OPT_NUM = re.compile(r"\b(?:option|slot|number|no\.?|#)\s*(\d)\b", re.I)


def _slot_local_start(slot: Slot) -> datetime:
    if slot.timezone:
        try:
            from zoneinfo import ZoneInfo

            return slot.scheduled_start.astimezone(ZoneInfo(slot.timezone))
        except Exception:
            pass
    return slot.scheduled_start


def _slot_matches_weekday(slot: Slot, key: str, wd: int) -> bool:
    if slot.display_label and re.search(rf"\b{key}[a-z]*\b", slot.display_label, re.I):
        return True
    return _slot_local_start(slot).weekday() == wd


def _slot_matches_time(slot: Slot, hour: int, minute: int) -> bool:
    if slot.display_label:
        if m := _TIME.search(slot.display_label):
            dh = int(m.group(1)) % 12 + (12 if m.group(3).lower().startswith("p") else 0)
            dm = int(m.group(2) or 0)
            return dh == hour and dm == minute
    local_start = _slot_local_start(slot)
    return local_start.hour == hour and local_start.minute == minute


def match_slot_selection(text: str, offered: list[Slot]) -> Slot | None:
    """Map a visitor reply onto one of the slots we actually offered; None if unclear."""
    if not offered:
        return None
    low = text.lower()
    for slot in offered:
        if (slot.slot_id and slot.slot_id.lower() in low) or (
            slot.display_label and slot.display_label.lower() in low
        ):
            return slot
    idx = None
    if m := (_BARE_NUM.match(text) or _OPT_NUM.search(text)):
        idx = int(m.group(1))
    else:
        for word, n in _ORDINALS.items():
            if re.search(rf"\b{word}\b", low):
                idx = n
                break
        if idx is None and re.search(r"\blast\b", low):
            idx = len(offered)
    if idx is not None:
        return offered[idx - 1] if 1 <= idx <= len(offered) else None
    candidates = list(offered)
    filtered = False
    for key, wd in _DAYS.items():
        if re.search(rf"\b{key}[a-z]*\b", low):
            candidates = [s for s in candidates if _slot_matches_weekday(s, key, wd)]
            filtered = True
            break
    if m := _TIME.search(text):
        hour = int(m.group(1)) % 12 + (12 if m.group(3).lower().startswith("p") else 0)
        minute = int(m.group(2) or 0)
        candidates = [s for s in candidates if _slot_matches_time(s, hour, minute)]
        filtered = True
    return candidates[0] if filtered and len(candidates) == 1 else None


def resolve_property(text: str, refs: list[PropertyRef]) -> str | None:
    """Which recommended property is the visitor talking about? None if unclear."""
    low = text.lower()
    hits = [r.id for r in refs if r.title.lower() in low]
    if len(hits) == 1:
        return hits[0]
    for word, n in _ORDINALS.items():
        if re.search(rf"\b{word}\s+(?:one|property|listing|home|condo|apartment|house)\b", low) and n <= len(refs):
            return refs[n - 1].id
    return None


def format_slot(slot: Slot) -> str:
    if slot.display_label:
        return slot.display_label
    s = _slot_local_start(slot)
    return f"{s:%a %d %b}, {s.hour % 12 or 12}:{s:%M} {'AM' if s.hour < 12 else 'PM'}"


def now_utc() -> datetime:
    from datetime import timezone

    return datetime.now(timezone.utc)
