import os
import time

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"


def get_llm():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is not set. Check your .env file."
        )

    return Groq(api_key=api_key)


def generate_text(
    prompt: str,
    max_output_tokens: int = 500,
    json_mode: bool = False,
) -> str:
    client = get_llm()
    last_error = None

    for attempt in range(3):
        try:
            request = {
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                "temperature": 0.2,
                "max_completion_tokens": max_output_tokens,
            }

            if json_mode:
                request["response_format"] = {
                    "type": "json_object"
                }

            response = client.chat.completions.create(**request)

            choice = response.choices[0]
            text = choice.message.content

            if text and text.strip():
                if (
                    choice.finish_reason == "length"
                    and json_mode
                ):
                    raise RuntimeError(
                        "Groq truncated the JSON response because "
                        "the completion token limit was reached."
                    )

                return text.strip()

            last_error = RuntimeError(
                "Groq returned an empty response."
            )

        except Exception as error:
            last_error = error

        if attempt < 2:
            time.sleep(2)

    raise RuntimeError(
        f"Groq failed to generate a response after 3 attempts: "
        f"{last_error}"
    )