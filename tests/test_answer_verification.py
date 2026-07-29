from backend.app.agent.nodes import verify_answer_node


def main():

    state = {
        "query": "What is RPC?",
        "answer": (
            "RPC is a communication technique that allows "
            "a program to call a function on another computer."
        ),
        "relevant_documents": [
            {
                "content": (
                    "RPC is an inter-process communication technique "
                    "used for client-server applications."
                )
            }
        ],
    }

    result = verify_answer_node(state)

    print("=" * 70)
    print("ANSWER VERIFICATION TEST")
    print("=" * 70)

    print("Answer supported:",
          result.get("answer_supported"))

    print("Decision:",
          result.get("decision"))

    print("Verification reason:",
          result.get("verification_reason"))

    print("=" * 70)


if __name__ == "__main__":
    main()