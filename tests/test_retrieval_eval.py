from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank
from backend.app.retrieval.reranker import filter_relevant


TEST_CASES = [
    {
        "query": "What is RPC?",
        "expected_phrases": [
            "remote procedure call",
            "rpc",
        ],
    },
    {
        "query": "What is the role of an RPC stub?",
        "expected_phrases": [
            "stub",
            "rpc",
        ],
    },
    {
        "query": "What is the role of a skeleton in RPC?",
        "expected_phrases": [
            "skeleton",
            "rpc",
        ],
    },
]


def contains_expected_phrase(document, expected_phrases):
    content = document.get("content", "").lower()

    return any(
        phrase.lower() in content
        for phrase in expected_phrases
    )


def evaluate_query(test_case):
    query = test_case["query"]
    expected_phrases = test_case["expected_phrases"]

    print("\n" + "=" * 80)
    print(f"QUERY: {query}")
    print("=" * 80)

    retrieved_documents = retrieve(
        query=query,
        top_k=10,
    )

    reranked_documents = rerank(
        query=query,
        documents=retrieved_documents,
        top_k=5,
    )

    relevant_documents = filter_relevant(
        reranked_documents,
        min_score=-4.0,
    )

    print(f"Retrieved documents: {len(retrieved_documents)}")
    print(f"Reranked documents: {len(reranked_documents)}")
    print(f"Filtered documents: {len(relevant_documents)}")

    reciprocal_rank = 0.0
    hit_at_5 = 0

    for rank, document in enumerate(reranked_documents, start=1):
        matched = contains_expected_phrase(
            document,
            expected_phrases,
        )

        print(f"\nRank: {rank}")
        print(f"Rerank score: {document.get('rerank_score')}")
        print(f"Expected phrase found: {matched}")
        print(f"Content: {document.get('content', '')[:300]}")

        if matched and reciprocal_rank == 0.0:
            reciprocal_rank = 1.0 / rank

        if matched:
            hit_at_5 = 1

    print(f"\nHit@5: {hit_at_5}")
    print(f"Reciprocal Rank: {reciprocal_rank:.3f}")

    return hit_at_5, reciprocal_rank


def main():
    total_hit_at_5 = 0
    total_reciprocal_rank = 0.0

    for test_case in TEST_CASES:
        hit_at_5, reciprocal_rank = evaluate_query(test_case)

        total_hit_at_5 += hit_at_5
        total_reciprocal_rank += reciprocal_rank

    number_of_queries = len(TEST_CASES)

    hit_at_5_average = total_hit_at_5 / number_of_queries
    mean_reciprocal_rank = (
        total_reciprocal_rank / number_of_queries
    )

    print("\n" + "=" * 80)
    print("OVERALL RETRIEVAL EVALUATION")
    print("=" * 80)
    print(f"Number of queries: {number_of_queries}")
    print(f"Hit@5: {hit_at_5_average:.3f}")
    print(f"MRR: {mean_reciprocal_rank:.3f}")
    print("=" * 80)


if __name__ == "__main__":
    main()