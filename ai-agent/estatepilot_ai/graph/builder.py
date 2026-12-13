from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .nodes import AssistantNodes
from .state import AssistantState


def build_graph(nodes: AssistantNodes):
    """
    START -> load_conversation -> analyze_message -> update_state -> score_lead
          -> route -> { appointment | search_properties | plan_response }
          -> plan_response -> compose_response -> persist -> END
    """
    g = StateGraph(AssistantState)
    g.add_node("load_conversation", nodes.load_conversation)
    g.add_node("analyze_message", nodes.analyze_message)
    g.add_node("update_state", nodes.update_state)
    g.add_node("score_lead", nodes.score_lead)
    g.add_node("search_properties", nodes.search_properties)
    g.add_node("appointment", nodes.appointment)
    g.add_node("plan_response", nodes.plan_response)
    g.add_node("compose_response", nodes.compose_response)
    g.add_node("persist", nodes.persist)

    g.add_edge(START, "load_conversation")
    g.add_edge("load_conversation", "analyze_message")
    g.add_edge("analyze_message", "update_state")
    g.add_edge("update_state", "score_lead")
    g.add_conditional_edges("score_lead", nodes.route, {
        "appointment": "appointment", "search": "search_properties", "plan": "plan_response"})
    g.add_edge("appointment", "plan_response")
    g.add_edge("search_properties", "plan_response")
    g.add_edge("plan_response", "compose_response")
    g.add_edge("compose_response", "persist")
    g.add_edge("persist", END)
    return g.compile()
