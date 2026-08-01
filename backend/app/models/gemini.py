import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

MODEL_NAME = "gemini-3.5-flash"


def get_llm():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Check your .env file."
        )

    return genai.Client(
        api_key=api_key
    )


def generate_text(
    prompt: str,
    max_output_tokens: int = 500,
) -> str:

    client = get_llm()

    last_error = None

    for attempt in range(3):

        try:

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    max_output_tokens=max_output_tokens,
                    temperature=0.2,
                ),
            )

            if response.text:
                return response.text.strip()

            if response.candidates:

                candidate = response.candidates[0]

                if (
                    candidate.content
                    and candidate.content.parts
                ):

                    text_parts = []

                    for part in candidate.content.parts:

                        if getattr(
                            part,
                            "text",
                            None
                        ):

                            text_parts.append(
                                part.text
                            )

                    if text_parts:
                        return "".join(
                            text_parts
                        ).strip()

            last_error = RuntimeError(
                "Gemini returned an empty response."
            )

        except Exception as error:

            last_error = error

        if attempt < 2:
            time.sleep(2)

    raise RuntimeError(
        f"Gemini failed to generate a response after 3 attempts: {last_error}"
    )