from langgraph.graph import StateGraph, END

from backend.app.agent.state import AgentState
from backend.app.agent.nodes import (
    retrieve_and_rerank_node,
    check_evidence_node,
    retry_node,
)


def decide_next_step(state: AgentState):
    """
    Decide what the agent should do after checking evidence.
    """

    # Evidence is sufficient → finish retrieval stage
    if state.get("evidence_sufficient", False):
        return "generate"

    # Evidence is insufficient → check retry limit
    retry_count = state.get("retry_count", 0)

    if retry_count >= 2:
        return "stop"

    return "retry"


def build_agent_graph():
    """
    Build the VidyaSathi Agentic RAG workflow.
    """

    graph = StateGraph(AgentState)

    # -------------------------
    # Add nodes
    # -------------------------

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

    # -------------------------
    # Entry point
    # -------------------------

    graph.set_entry_point("retrieve")

    # -------------------------
    # Retrieval → Evidence check
    # -------------------------

    graph.add_edge(
        "retrieve",
        "check_evidence"
    )

    # -------------------------
    # Evidence decision
    # -------------------------

    graph.add_conditional_edges(
        "check_evidence",
        decide_next_step,
        {
            "generate": END,
            "retry": "retry",
            "stop": END,
        }
    )

    # -------------------------
    # Retry → Retrieval
    # -------------------------

    graph.add_edge(
        "retry",
        "retrieve"
    )

    return graph.compile()