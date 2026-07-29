from backend.app.models.llm import generate_text


def main():

    print("=" * 70)
    print("GEMINI LLM TEST")
    print("=" * 70)

    question = "What is RPC?"

    prompt = f"""
You are an academic assistant for engineering students.

Answer the question completely and clearly.

Do NOT give only a phrase or one short sentence.

Include:
1. Definition
2. Explanation
3. How it works
4. A simple example if appropriate

Question:
{question}
"""

    answer = generate_text(
        prompt=prompt,
        max_output_tokens=8000,
    )

    print("\nQUESTION:")
    print(question)

    print("\nMODEL ANSWER:")
    print(answer)

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()