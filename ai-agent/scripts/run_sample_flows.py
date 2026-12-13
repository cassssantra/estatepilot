"""Runs scripted conversations against the in-memory FakeGateway in OFFLINE mode (no LLM keys),
so replies come from the deterministic renderer. Usage: python scripts/run_sample_flows.py"""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from estatepilot_ai import AssistantService, ChatTurnInput, Settings
from estatepilot_ai.testing import FakeGateway

FLOWS = {
    "1_buyer_to_booking": ["I'm looking for a 2-bedroom condo in Miami under $900,000", "Show me options", "Demo Bayview Condo looks good, can I book a viewing of Demo Bayview Condo?", "2", "my name is Sam Lee, sam@example.com", "yes, you can email me"],
    "2_no_match": ["I'm looking for a 6-bedroom mansion in Miami under $100,000", "Let's raise the budget to $3 million"],
    "3_vague_visitor": ["hello", "I want to rent", "A 2-bedroom in Brickell under $4,000 a month, ASAP"],
    "4_consent_declined": ["buy a condo in Miami, jane@example.com", "please don't contact me"],
}


async def main():
    for name, turns in FLOWS.items():
        gw = FakeGateway()
        svc = AssistantService(gw, llm=None, settings=Settings())
        cid = None
        print(f"\n===== {name} =====")
        for t in turns:
            out = await svc.handle_message(ChatTurnInput(conversation_id=cid, message=t))
            cid = out.conversation_id
            lead = f"{out.lead.score}/{out.lead.category}" if out.lead else "none"
            print(f"\nVISITOR: {t}\nASSISTANT: {out.assistant_message}\n[lead={lead} recs={[p.id for p in out.recommendations]} slots={[s.slot_id for s in out.available_slots]} appointment={out.appointment.id if out.appointment else None}]")

asyncio.run(main())
