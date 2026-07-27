from sentence_transformers import CrossEncoder


# Local reranking model
MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

reranker = CrossEncoder(MODEL_NAME)


def rerank(
    query: str,
    documents: list[dict],
    top_k: int = 3
):

    if not documents:
        return []

    # Create query-document pairs
    pairs = [
        [query, document["content"]]
        for document in documents
    ]

    # Calculate relevance scores
    scores = reranker.predict(pairs)

    ranked_documents = []

    for document, score in zip(documents, scores):

        result = document.copy()

        result["rerank_score"] = float(score)

        ranked_documents.append(result)

    # Highest score = most relevant
    ranked_documents.sort(
        key=lambda x: x["rerank_score"],
        reverse=True
    )

    return ranked_documents[:top_k]


def filter_relevant(
    documents: list[dict],
    min_score: float = -4.0
):

    relevant_documents = [
        document
        for document in documents
        if document["rerank_score"] >= min_score
    ]

    return relevant_documents