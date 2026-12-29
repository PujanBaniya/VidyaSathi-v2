
from langgraph.graph import StateGraph, END

from backend.app.agent.state import AgentState

from backend.app.agent.nodes import (
    MAX_RETRIEVAL_RETRIES,
    query_analyzer_node,
    retrieve_and_rerank_node,
    check_evidence_node,
    retry_node,
    generate_answer_node,
    verify_answer_node,
    regenerate_answer_node,
    retrieve_visuals_node,
)


# --------------------------------------------------
# 1. EVIDENCE ROUTING
# --------------------------------------------------

def decide_next_step(state: AgentState):
    """Decide whether to generate, retry, or stop."""

    decision = state.get("decision")

    if decision == "EVIDENCE_CHECK_FAILED":
        return "stop"

    if (
        state.get("evidence_sufficient", False)
        and decision == "GENERATE_ANSWER"
    ):
        return "generate"

    retry_count = state.get("retry_count", 0)

    if retry_count < MAX_RETRIEVAL_RETRIES:
        return "retry"

    return "stop"


# --------------------------------------------------
# 2. ANSWER VERIFICATION ROUTING
# --------------------------------------------------

def decide_after_verification(state: AgentState):
    """
    Decide whether to regenerate, retrieve visuals,
    or finish the agent workflow.
    """

    if state.get("decision") == "REGENERATE_ANSWER":
        return "regenerate"

    if (
        state.get("decision") == "ANSWER_VERIFIED"
        and state.get("answer_supported") is True
        and state.get("visual_required", False)
    ):
        return "visual"

    return "stop"


# --------------------------------------------------
# 3. ANSWER REGENERATION ROUTING
# --------------------------------------------------

def decide_after_regeneration(state: AgentState):
    """Decide whether to generate the answer again."""

    if state.get("decision") == "REGENERATING_ANSWER":
        return "generate"

    return "stop"


# --------------------------------------------------
# 4. FINALIZE INSUFFICIENT EVIDENCE
# --------------------------------------------------

def finalize_no_evidence_node(state: AgentState) -> dict:
    """
    Return a safe response when sufficient academic
    evidence cannot be found or assessed.
    """

    decision = state.get("decision")

    if decision == "EVIDENCE_CHECK_FAILED":
        reason = (
            state.get("evidence_reason")
            or "Academic evidence could not be assessed reliably."
        )
    else:
        reason = (
            state.get("evidence_reason")
            or "No sufficient academic evidence was found "
               "after the retrieval retries."
        )

    print("\nFINAL RESULT: INSUFFICIENT EVIDENCE")
    print("Reason:", reason)

    return {
        **state,
        "answer": (
            "The available academic material does not contain "
            "sufficient information to answer this question. "
            "Please try asking a question related to the "
            "available study materials."
        ),
        "answer_supported": False,
        "evidence_sufficient": False,
        "verification_reason": reason,
        "decision": "NO_EVIDENCE",
    }


# --------------------------------------------------
# 5. BUILD LANGGRAPH
# --------------------------------------------------

def build_agent_graph():

    graph = StateGraph(AgentState)

    # Register nodes.
    graph.add_node("analyze_query", query_analyzer_node)
    graph.add_node("retrieve", retrieve_and_rerank_node)
    graph.add_node("check_evidence", check_evidence_node)
    graph.add_node("retry", retry_node)
    graph.add_node("generate", generate_answer_node)
    graph.add_node("verify", verify_answer_node)
    graph.add_node("regenerate", regenerate_answer_node)
    graph.add_node("finalize_no_evidence", finalize_no_evidence_node)
    graph.add_node("retrieve_visuals", retrieve_visuals_node)

    # Entry point.
    graph.set_entry_point("analyze_query")

    # Query analysis -> retrieval -> evidence assessment.
    graph.add_edge("analyze_query", "retrieve")
    graph.add_edge("retrieve", "check_evidence")

    # Evidence routing.
    graph.add_conditional_edges(
        "check_evidence",
        decide_next_step,
        {
            "generate": "generate",
            "retry": "retry",
            "stop": "finalize_no_evidence",
        },
    )

    # Retrieval retry loop.
    graph.add_edge("retry", "retrieve")

    # Answer generation -> verification.
    graph.add_edge("generate", "verify")

    # Verification routing (REGISTERED ONLY ONCE).
    graph.add_conditional_edges(
        "verify",
        decide_after_verification,
        {
            "regenerate": "regenerate",
            "visual": "retrieve_visuals",
            "stop": END,
        },
    )

    # Answer regeneration routing.
    graph.add_conditional_edges(
        "regenerate",
        decide_after_regeneration,
        {
            "generate": "generate",
            "stop": END,
        },
    )

    # Visual retrieval -> finish.
    graph.add_edge("retrieve_visuals", END)

    # Insufficient evidence -> finish.
    graph.add_edge("finalize_no_evidence", END)

    return graph.compile()
