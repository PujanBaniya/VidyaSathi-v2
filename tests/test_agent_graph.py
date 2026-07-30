from backend.app.agent.graph import build_agent_graph


def main():

    print("=" * 70)
    print("VIDYASATHI AGENT GRAPH TEST")
    print("=" * 70)

    agent = build_agent_graph()

    print("\nGRAPH STRUCTURE")
    print(agent.get_graph().draw_ascii())

    initial_state = {
        "query": "How can a program call a function running on another computer?",
        "retry_count": 0,
        "answer_retry_count": 0,
    }

    print("\nSTARTING AGENT...\n")

    result = agent.invoke(initial_state)

    print("\n" + "=" * 70)
    print("FINAL AGENT STATE")
    print("=" * 70)

    print("Query:")
    print(result.get("query"))

    print("\nRetrieved:",
          len(result.get("retrieved_documents", [])))

    print("Reranked:",
          len(result.get("reranked_documents", [])))

    print("Relevant:",
          len(result.get("relevant_documents", [])))

    print("\nEvidence sufficient:",
          result.get("evidence_sufficient"))

    print("Decision:",
          result.get("decision"))

    print("Retrieval retry count:",
          result.get("retry_count", 0))

    print("Answer retry count:",
          result.get("answer_retry_count", 0))

    print("Answer supported:",
          result.get("answer_supported"))

    print("Verification reason:",
          result.get(
              "verification_reason",
              "Not available"
          ))

    print("\n" + "=" * 70)
    print("GENERATED ANSWER")
    print("=" * 70)

    print(
        result.get(
            "answer",
            "No answer generated."
        )
    )

    print("=" * 70)


if __name__ == "__main__":
    main()