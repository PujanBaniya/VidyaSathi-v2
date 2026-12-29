
from typing import TypedDict


class AgentState(TypedDict, total=False):

    # Student question
    query: str

    # Query analysis
    query_type: str
    search_strategy: str
    search_queries: list[str]
    expanded_queries: list[str]
    retrieval_query: str
    active_query: str

    # Retrieval
    retrieved_documents: list
    reranked_documents: list
    relevant_documents: list

    # Automatically detected metadata
    detected_subjects: list[str]
    detected_chapters: list[str]

    # Evidence checking
    evidence_sufficient: bool
    evidence_reason: str

    # Agent control
    decision: str
    retry_count: int

    # Answer generation and verification
    answer: str
    answer_supported: bool
    verification_reason: str
    answer_retry_count: int

    # Adaptive learning
    proficiency_level: str
    difficulty_level: str

    # Intent and mathematics
    intent: str
    math_expression: str
    math_result: str
    math_steps: list

    # Visual retrieval
    visual_required: bool
    visual_type: str
    visual_output: str
    visuals: list[dict]
