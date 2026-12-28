"""LangGraph wiring: state + conditional routing + human handoff.

    calling -> (confirmed/reschedule?) -> detail -> decision
            -> (anything else) --------------------> decision
    decision -> (needs human?) -> human_handoff -> END
             -> (otherwise) ----------------------> END
"""
from langgraph.graph import StateGraph, END

from .agents import calling_agent, detail_agent, decision_agent
from .state import CallState


def route_after_calling(state: CallState) -> str:
    if state["call_status"] in ("confirmed", "reschedule"):
        return "detail"
    return "decision"


def route_after_decision(state: CallState) -> str:
    if state["decision"]["action"] == "human_handoff":
        return "human_handoff"
    return END


def human_handoff(state: CallState) -> CallState:
    transcript = list(state.get("transcript", []))
    transcript.append(
        f"[Human handoff] Reason: {state['decision']['reason']}")
    return {**state, "transcript": transcript}


def build_graph():
    graph = StateGraph(CallState)
    graph.add_node("calling", calling_agent)
    graph.add_node("detail", detail_agent)
    graph.add_node("decision", decision_agent)
    graph.add_node("human_handoff", human_handoff)

    graph.set_entry_point("calling")
    graph.add_conditional_edges("calling", route_after_calling,
                                {"detail": "detail", "decision": "decision"})
    graph.add_edge("detail", "decision")
    graph.add_conditional_edges("decision", route_after_decision,
                                {"human_handoff": "human_handoff", END: END})
    graph.add_edge("human_handoff", END)
    return graph.compile()
