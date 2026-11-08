# import os
# from dotenv import load_dotenv

# load_dotenv()

# key = os.getenv("GEMINI_API_KEY")

# if key:
#     print("✓ Gemini API key loaded successfully")
#     print("Key starts with:", key[:8] + "...")
# else:
#     print("✗ Gemini API key NOT found")

from backend.app.retrieval.retriever import retrieve
from backend.app.retrieval.reranker import rerank, filter_relevant


def main():

    query = "what is DBMS?"

    print("=" * 70)
    print("VIDYASATHI RETRIEVAL TEST")
    print("=" * 70)

    print("\nQUERY")
    print(query)

    retrieved_documents = retrieve(
        query=query,
        top_k=10
    )

    print("\nRetrieved:", len(retrieved_documents))

    reranked_documents = rerank(
        query=query,
        documents=retrieved_documents,
        top_k=5
    )

    print("Reranked:", len(reranked_documents))

    relevant_documents = filter_relevant(
        reranked_documents,
        min_score=-4.0
    )

    print("Relevant:", len(relevant_documents))

    print("\n" + "=" * 70)
    print("TOP RERANKED DOCUMENTS")
    print("=" * 70)

    for i, document in enumerate(
        reranked_documents,
        start=1
    ):

        print(f"\nDOCUMENT {i}")
        print("Rerank score:", document["rerank_score"])
        print("Content:")
        print(document["content"][:500])

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()