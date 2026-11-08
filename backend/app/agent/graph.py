from langgraph.graph import StateGraph, END

from backend.app.agent.state import AgentState
from backend.app.agent.nodes import (
    query_analyzer_node,
    retrieve_and_rerank_node,
    check_evidence_node,
    retry_node,
    generate_answer_node,
    verify_answer_node,
    regenerate_answer_node,
)


def decide_next_step(state: AgentState):
    if state.get("evidence_sufficient", False):
        return "generate"

    retry_count = state.get("retry_count", 0)

    if retry_count >= 2:
        return "stop"

    return "retry"


def decide_after_verification(state: AgentState):
    if state.get("decision") == "REGENERATE_ANSWER":
        return "regenerate"

    return "stop"


def decide_after_regeneration(state: AgentState):
    if state.get("decision") == "REGENERATING_ANSWER":
        return "generate"

    return "stop"


def build_agent_graph():
    graph = StateGraph(AgentState)

    graph.add_node("analyze_query", query_analyzer_node)
    graph.add_node("retrieve", retrieve_and_rerank_node)
    graph.add_node("check_evidence", check_evidence_node)
    graph.add_node("retry", retry_node)
    graph.add_node("generate", generate_answer_node)
    graph.add_node("verify", verify_answer_node)
    graph.add_node("regenerate", regenerate_answer_node)

    graph.set_entry_point("analyze_query")

    graph.add_edge("analyze_query", "retrieve")
    graph.add_edge("retrieve", "check_evidence")

    graph.add_conditional_edges(
        "check_evidence",
        decide_next_step,
        {
            "generate": "generate",
            "retry": "retry",
            "stop": END,
        },
    )

    graph.add_edge("retry", "retrieve")
    graph.add_edge("generate", "verify")

    graph.add_conditional_edges(
        "verify",
        decide_after_verification,
        {
            "regenerate": "regenerate",
            "stop": END,
        },
    )

    graph.add_conditional_edges(
        "regenerate",
        decide_after_regeneration,
        {
            "generate": "generate",
            "stop": END,
        },
    )

    return graph.compile()
