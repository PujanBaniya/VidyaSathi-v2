from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant


def retrieve_and_rerank_node(state: dict) -> dict:
    """
    Retrieve academic content from ChromaDB,
    rerank it, and filter weak evidence.
    """

    query = state["query"]

    # 1. Vector retrieval
    retrieved_documents = retrieve(
        query=query,
        top_k=10
    )

    # 2. Cross-encoder reranking
    reranked_documents = rerank(
        query=query,
        documents=retrieved_documents,
        top_k=5
    )

    # 3. Filter weak results
    relevant_documents = filter_relevant(
        reranked_documents,
        min_score=-4.0
    )

    return {
        **state,
        "retrieved_documents": retrieved_documents,
        "reranked_documents": reranked_documents,
        "relevant_documents": relevant_documents,
    }


def check_evidence_node(state: dict) -> dict:
  

    relevant_documents = state.get(
        "relevant_documents",
        []
    )

    if not relevant_documents:
        return {
            **state,
            "evidence_sufficient": False,
            "decision": "RETRIEVE_AGAIN",
        }

    return {
        **state,
        "evidence_sufficient": True,
        "decision": "GENERATE_ANSWER",
    }


def retry_node(state: dict) -> dict:
    """
    Track how many times the agent has attempted retrieval.
    """

    retry_count = state.get("retry_count", 0)

    return {
        **state,
        "retry_count": retry_count + 1,
    }