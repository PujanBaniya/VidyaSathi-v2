from typing import TypedDict


class AgentState(TypedDict, total=False):

    query: str

    query_type: str
    search_strategy: str
    search_queries: list

    retrieved_documents: list
    reranked_documents: list
    relevant_documents: list

    evidence_sufficient: bool
    decision: str
    retry_count: int

    answer: str
    answer_supported: bool
    verification_reason: str
    answer_retry_count: int

    proficiency_level: str
    difficulty_level: str