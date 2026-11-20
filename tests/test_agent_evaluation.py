
from backend.app.agent.graph import build_agent_graph


# --------------------------------------------------
# EVALUATION DATASET
# --------------------------------------------------

TEST_CASES = [
    {
        "query": "What is RPC?",
        "expected_phrases": [
            "remote procedure call",
            "inter-process communication",
        ],
    },
    {
        "query": "What is the role of an RPC stub?",
        "expected_phrases": [
            "client stub",
            "stub",
        ],
    },
    {
        "query": "What is the role of a skeleton in RPC?",
        "expected_phrases": [
            "skeleton",
            "server-side object",
        ],
    },
    {
        "query": "Explain the working of RPC.",
        "expected_phrases": [
            "client stub",
            "server",
            "remote procedure call",
        ],
    },
    {
        "query": "What are the advantages of RPC?",
        "expected_phrases": [
            "advantages",
            "message passing",
            "remote procedure call",
        ],
    },
    {
        "query": "Differentiate RPC and RMI.",
        "expected_phrases": [
            "rpc",
            "rmi",
            "remote method invocation",
        ],
    },
    {
        "query": "What is a distributed object?",
        "expected_phrases": [
            "distributed object",
            "remote object",
        ],
    },
]


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def contains_expected_phrase(document, phrases):
    content = document.get("content", "").lower()

    return any(
        phrase.lower() in content
        for phrase in phrases
    )


def calculate_reciprocal_rank(documents, phrases):
    for rank, document in enumerate(documents, start=1):
        if contains_expected_phrase(document, phrases):
            return 1.0 / rank

    return 0.0


def check_answer_completeness(answer):
    """
    Basic structural diagnostic only.
    This does not prove semantic completeness.
    """

    if not answer or not answer.strip():
        return False

    answer = answer.strip()

    # Avoid accepting extremely short answers as complete.
    if len(answer.split()) < 15:
        return False

    # Check whether the answer ends naturally.
    if answer[-1] not in ".!?":
        return False

    return True


# --------------------------------------------------
# RUN ONE COMPLETE AGENT TEST
# --------------------------------------------------

def evaluate_question(agent, test_case):

    query = test_case["query"]
    expected_phrases = test_case["expected_phrases"]

    print("\n" + "=" * 80)
    print("QUESTION:", query)
    print("=" * 80)

    initial_state = {
        "query": query,
        "retry_count": 0,
        "answer_retry_count": 0,
    }

    result = agent.invoke(initial_state)

    # ----------------------------------------------
    # RETRIEVAL EVALUATION
    # ----------------------------------------------

    retrieved_documents = result.get(
        "retrieved_documents", []
    )

    reranked_documents = result.get(
        "reranked_documents", []
    )

    relevant_documents = result.get(
        "relevant_documents", []
    )

    reciprocal_rank = calculate_reciprocal_rank(
        reranked_documents,
        expected_phrases,
    )

    hit_at_5 = int(reciprocal_rank > 0)

    # ----------------------------------------------
    # ANSWER EVALUATION
    # ----------------------------------------------

    answer = result.get("answer", "")

    answer_supported = result.get(
        "answer_supported", False
    )

    decision = result.get(
        "decision", "UNKNOWN"
    )

    evidence_sufficient = result.get(
        "evidence_sufficient", False
    )

    answer_complete = check_answer_completeness(
        answer
    )

    # ----------------------------------------------
    # DISPLAY RESULTS
    # ----------------------------------------------

    print("\nRETRIEVAL RESULTS")
    print("-" * 50)

    print("Retrieved:", len(retrieved_documents))
    print("Reranked:", len(reranked_documents))
    print("Relevant:", len(relevant_documents))

    print("Hit@5:", hit_at_5)
    print("Reciprocal Rank:", round(reciprocal_rank, 3))

    print("\nAGENT RESULTS")
    print("-" * 50)

    print("Evidence sufficient:", evidence_sufficient)
    print("Answer supported:", answer_supported)
    print("Answer complete (basic check):", answer_complete)
    print("Final decision:", decision)

    print(
        "Retrieval retries:",
        result.get("retry_count", 0)
    )

    print(
        "Answer retries:",
        result.get("answer_retry_count", 0)
    )

    print("\nGENERATED ANSWER")
    print("-" * 50)
    print(answer if answer else "No answer generated.")

    print("\nVERIFICATION REASON")
    print("-" * 50)

    print(
        result.get(
            "verification_reason",
            "No verification reason available.",
        )
    )

    # ----------------------------------------------
    # RETURN METRICS
    # ----------------------------------------------

    return {
        "query": query,
        "hit_at_5": hit_at_5,
        "reciprocal_rank": reciprocal_rank,
        "evidence_sufficient": evidence_sufficient,
        "answer_supported": answer_supported,
        "answer_complete": answer_complete,
        "verified": decision == "ANSWER_VERIFIED",
        "decision": decision,
    }


# --------------------------------------------------
# MAIN EVALUATION
# --------------------------------------------------

def main():

    print("=" * 80)
    print("VIDYASATHI COMPLETE AGENT EVALUATION")
    print("=" * 80)

    agent = build_agent_graph()

    results = []

    for test_case in TEST_CASES:

        result = evaluate_question(
            agent=agent,
            test_case=test_case,
        )

        results.append(result)

    # ----------------------------------------------
    # CALCULATE OVERALL METRICS
    # ----------------------------------------------

    total = len(results)

    hit_at_5 = sum(
        item["hit_at_5"] for item in results
    ) / total

    mrr = sum(
        item["reciprocal_rank"] for item in results
    ) / total

    evidence_rate = sum(
        item["evidence_sufficient"] for item in results
    ) / total

    verification_rate = sum(
        item["verified"] for item in results
    ) / total

    completeness_rate = sum(
        item["answer_complete"] for item in results
    ) / total

    print("\n" + "=" * 80)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 80)

    print("Total questions:", total)

    print(f"Hit@5: {hit_at_5:.2f}")
    print(f"Mean Reciprocal Rank: {mrr:.2f}")

    print(f"Evidence sufficiency rate: {evidence_rate:.2%}")
    print(f"Verification success rate: {verification_rate:.2%}")
    print(f"Basic answer completeness rate: {completeness_rate:.2%}")

    print("\nQUESTION-WISE RESULTS")
    print("-" * 80)

    for item in results:

        print("\nQuestion:", item["query"])
        print("Hit@5:", item["hit_at_5"])
        print("MRR:", round(item["reciprocal_rank"], 3))
        print("Verified:", item["verified"])
        print("Complete:", item["answer_complete"])
        print("Decision:", item["decision"])

    print("\n" + "=" * 80)
    print("EVALUATION FINISHED")
    print("=" * 80)


if __name__ == "__main__":
    main()
