from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant


query = "How does RPC improve network security?"



retrieved = retrieve(
    query,
    top_k=10
)


print("\n" + "=" * 70)
print("INITIAL RETRIEVAL")
print("=" * 70)

if not retrieved:
    print("No documents were retrieved.")

else:
    for i, result in enumerate(retrieved):

        metadata = result["metadata"]

        print(
            f"{i + 1}. "
            f"Page {metadata.get('page')} | "
            f"Chunk {metadata.get('chunk')} | "
            f"Distance: {result['distance']:.4f}"
        )



reranked = rerank(
    query,
    retrieved,
    top_k=3
)


print("\n" + "=" * 70)
print("AFTER RERANKING")
print("=" * 70)


if not reranked:
    print("No documents available for reranking.")

else:
    for i, result in enumerate(reranked):

        metadata = result["metadata"]

        print("\n" + "-" * 70)
        print(f"RESULT {i + 1}")

        print(
            f"Source: {metadata.get('source')}"
        )

        print(
            f"Page: {metadata.get('page')}"
        )

        print(
            f"Chunk: {metadata.get('chunk')}"
        )

        print(
            f"Chroma distance: "
            f"{result['distance']:.4f}"
        )

        print(
            f"Rerank score: "
            f"{result['rerank_score']:.4f}"
        )

        print("\nContent:")
        print(result["content"][:700])



relevant = filter_relevant(
    reranked,
    min_score=-4.0
)


print("\n" + "=" * 70)
print("RELEVANCE FILTER")
print("=" * 70)


if not relevant:

    print(
        "NO SUFFICIENTLY RELEVANT "
        "CONTEXT FOUND."
    )

else:

    print(
        f"Relevant chunks found: "
        f"{len(relevant)}"
    )

    for i, result in enumerate(relevant):

        metadata = result["metadata"]

        print("\n" + "-" * 70)

        print(
            f"RELEVANT RESULT {i + 1}"
        )

        print(
            f"Source: {metadata.get('source')}"
        )

        print(
            f"Page: {metadata.get('page')}"
        )

        print(
            f"Chunk: {metadata.get('chunk')}"
        )

        print(
            f"Rerank score: "
            f"{result['rerank_score']:.4f}"
        )

        print("\nContent:")
        print(result["content"][:700])


print("\n" + "=" * 70)
print("RETRIEVAL PIPELINE STATUS")
print("=" * 70)


if relevant:

    print("✓ Retrieval successful")
    print("✓ Reranking successful")
    print("✓ Relevant context found")
    print(
        f"✓ {len(relevant)} chunks "
        f"passed the relevance filter"
    )

else:

    print("✓ Retrieval completed")
    print("✓ Reranking completed")
    print("✗ No sufficiently relevant context found")