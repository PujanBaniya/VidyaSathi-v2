from backend.app.models.gemini import generate_text as gemini_generate
from backend.app.models.groq import generate_text as groq_generate


def generate_answer(
    prompt: str,
    max_output_tokens: int = 500,
) -> str:
    try:
        print("\nUsing Gemini for answer generation...")

        return gemini_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
        )

    except Exception as gemini_error:
        print(f"\nGemini failed: {gemini_error}")
        print("Switching to Groq...\n")

        return groq_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
        )


def verify_answer(
    prompt: str,
    max_output_tokens: int = 1500,
) -> str:
    try:
        print("\nUsing Groq for answer verification...")

        return groq_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
            json_mode=True,
        )

    except Exception as groq_error:
        print(f"\nGroq failed: {groq_error}")
        print("Switching to Gemini...\n")

        return gemini_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
            json_mode=True,
        )