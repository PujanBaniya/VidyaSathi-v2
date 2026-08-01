from backend.app.models.router import (
    generate_answer,
    verify_answer,
)


def main():

    print("=" * 70)
    print("MODEL ROUTER TEST")
    print("=" * 70)

    answer = generate_answer(
        prompt="Explain Remote Procedure Call."
    )

    print("\nGenerated Answer:\n")
    print(answer)

    verification = verify_answer(
        prompt="""
Question:
What is RPC?

Academic Context:
RPC allows a client to invoke a procedure running on a remote server.

Generated Answer:
RPC allows a client to invoke a procedure running on another computer.
"""
    )

    print("\nVerification Output:\n")
    print(verification)


if __name__ == "__main__":
    main()