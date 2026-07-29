from langgraph.graph import StateGraph, END

from backend.app.agent.state import AgentState
from backend.app.agent.nodes import (
    retrieve_and_rerank_node,
    check_evidence_node,
    retry_node,
    generate_answer_node,
    verify_answer_node,
)


def decide_evidence_step(state: AgentState):
    if state.get("evidence_sufficient", False):
        return "generate"

    retry_count = state.get("retry_count", 0)

    if retry_count >= 2:
        return "stop"

    return "retry"


def decide_verification_step(state: AgentState):
    if state.get("answer_supported", False):
        return "finish"

    answer_retry_count = state.get(
        "answer_retry_count",
        0
    )

    if answer_retry_count >= 2:
        return "finish"

    return "regenerate"


def regenerate_answer_node(state: AgentState) -> dict:
    answer_retry_count = state.get(
        "answer_retry_count",
        0
    )

    return {
        **state,
        "answer_retry_count": answer_retry_count + 1,
    }


def build_agent_graph():
    graph = StateGraph(AgentState)

    graph.add_node(
        "retrieve",
        retrieve_and_rerank_node
    )

    graph.add_node(
        "check_evidence",
        check_evidence_node
    )

    graph.add_node(
        "retry",
        retry_node
    )

    graph.add_node(
        "generate",
        generate_answer_node
    )

    graph.add_node(
        "verify",
        verify_answer_node
    )

    graph.add_node(
        "regenerate",
        regenerate_answer_node
    )

    graph.set_entry_point("retrieve")

    graph.add_edge(
        "retrieve",
        "check_evidence"
    )

    graph.add_conditional_edges(
        "check_evidence",
        decide_evidence_step,
        {
            "generate": "generate",
            "retry": "retry",
            "stop": END,
        }
    )

    graph.add_edge(
        "retry",
        "retrieve"
    )

    graph.add_edge(
        "generate",
        "verify"
    )

    graph.add_conditional_edges(
        "verify",
        decide_verification_step,
        {
            "finish": END,
            "regenerate": "regenerate",
        }
    )

    graph.add_edge(
        "regenerate",
        "generate"
    )

    return graph.compile()