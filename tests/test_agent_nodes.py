from backend.app.agent.nodes import (
    retrieve_and_rerank_node,
    check_evidence_node,
)


def main():

    state = {
        "query": "What is RPC?"
    }

    print("=" * 70)
    print("AGENT NODE TEST")
    print("=" * 70)

    # Run retrieval + reranking
    state = retrieve_and_rerank_node(state)

    print("\nRetrieved:", len(state["retrieved_documents"]))
    print("Reranked:", len(state["reranked_documents"]))
    print("Relevant:", len(state["relevant_documents"]))

    # Run evidence checker
    state = check_evidence_node(state)

    print("\nEvidence sufficient:",
          state["evidence_sufficient"])

    print("Decision:",
          state["decision"])

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()