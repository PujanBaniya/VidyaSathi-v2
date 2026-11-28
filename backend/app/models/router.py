
from backend.app.models.gemini import generate_text as gemini_generate
from backend.app.models.groq import generate_text as groq_generate


def generate_answer(
    prompt: str,
    max_output_tokens: int = 500,
) -> str:
    """
    Generate an answer using Gemini first.
    Automatically switch to Groq if Gemini fails.
    """

    try:
        print("\nUsing Gemini for answer generation...")

        response = gemini_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
        )

        if not isinstance(response, str) or not response.strip():
            raise ValueError("Gemini returned an empty response.")

        print("\nGemini generation successful.")

        return response.strip()

    except Exception as gemini_error:
        print(f"\nGemini generation failed: {gemini_error}")
        print("Switching to Groq fallback...\n")

    try:
        print("Using Groq for answer generation...")

        response = groq_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
        )

        if not isinstance(response, str) or not response.strip():
            raise ValueError("Groq returned an empty response.")

        print("\nGroq generation successful.")

        return response.strip()

    except Exception as groq_error:
        print(f"\nGroq generation failed: {groq_error}")

        raise RuntimeError(
            "Both Gemini and Groq failed to generate an answer. "
            f"Gemini error: {gemini_error}. "
            f"Groq error: {groq_error}."
        ) from groq_error


def verify_answer(
    prompt: str,
    max_output_tokens: int = 1500,
) -> str:
    """
    Verify an answer using Groq first.
    Switch to Gemini if Groq fails.
    """

    try:
        print("\nUsing Groq for answer verification...")

        response = groq_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
            json_mode=True,
        )

        if not isinstance(response, str) or not response.strip():
            raise ValueError("Groq returned an empty verification response.")

        print("\nGroq verification successful.")

        return response.strip()

    except Exception as groq_error:
        print(f"\nGroq verification failed: {groq_error}")
        print("Switching to Gemini verification fallback...\n")

    try:
        print("Using Gemini for answer verification...")

        response = gemini_generate(
            prompt=prompt,
            max_output_tokens=max_output_tokens,
            json_mode=True,
        )

        if not isinstance(response, str) or not response.strip():
            raise ValueError("Gemini returned an empty verification response.")

        print("\nGemini verification successful.")

        return response.strip()

    except Exception as gemini_error:
        print(f"\nGemini verification failed: {gemini_error}")

        raise RuntimeError(
            "Both Groq and Gemini failed during answer verification. "
            f"Groq error: {groq_error}. "
            f"Gemini error: {gemini_error}."
        ) from gemini_error
