from backend.app.models.groq import generate_text


def main():

    print("=" * 70)
    print("GROQ TEST")
    print("=" * 70)

    response = generate_text(
        prompt="What is Remote Procedure Call (RPC)?",
        max_output_tokens=1000,
    )

    print(response)


if __name__ == "__main__":
    main()