from typing import TypedDict


class AgentState(TypedDict, total=False):

    # -------------------------
    # User query
    # -------------------------
    query: str

    # -------------------------
    # Retrieval
    # -------------------------
    retrieved_documents: list
    reranked_documents: list
    relevant_documents: list

    # -------------------------
    # Agent decision
    # -------------------------
    evidence_sufficient: bool
    decision: str
    retry_count: int

    # -------------------------
    # Answer generation
    # -------------------------
    answer: str

    # -------------------------
    # Adaptive learning
    # -------------------------
    proficiency_level: str
    difficulty_level: str