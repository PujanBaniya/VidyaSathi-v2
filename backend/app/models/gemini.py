import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

MODEL_NAME = "gemini-3.5-flash"

MAX_ATTEMPTS = 3
MAX_OUTPUT_TOKEN_LIMIT = 4096


def get_llm():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Check your .env file."
        )

    return genai.Client(api_key=api_key)


def get_finish_reason(response) -> str:
    """Return the first candidate's finish reason as a string."""

    if not response.candidates:
        return "UNKNOWN"

    candidate = response.candidates[0]
    reason = candidate.finish_reason

    if reason is None:
        return "UNKNOWN"

    return str(getattr(reason, "name", reason)).upper().split(".")[-1]


def extract_response_text(response) -> str:
    """Extract text from a Gemini response."""

    if response.text and response.text.strip():
        return response.text.strip()

    if not response.candidates:
        return ""

    candidate = response.candidates[0]
    content = candidate.content

    if not content or not content.parts:
        return ""

    text_parts = [
        part.text
        for part in content.parts
        if getattr(part, "text", None)
    ]

    return "".join(text_parts).strip()


def is_daily_quota_exhausted(error: Exception) -> bool:
    """
    Detect Gemini daily quota exhaustion.

    Daily quota exhaustion will not be retried because
    waiting a few seconds cannot restore the daily quota.
    """

    error_message = str(error).lower()

    daily_quota_indicators = [
        "per day",
        "per-day",
        "daily quota",
        "daily limit",
        "requests per day",
        "generate_requests_per_day",
        "quota exceeded for quota metric",
    ]

    has_daily_indicator = any(
        indicator in error_message
        for indicator in daily_quota_indicators
    )

    is_quota_error = (
        "resource_exhausted" in error_message
        or "429" in error_message
        or "quota" in error_message
    )

    return has_daily_indicator and is_quota_error


def generate_text(
    prompt: str,
    max_output_tokens: int = 500,
    json_mode: bool = False,
) -> str:

    client = get_llm()

    current_token_budget = max_output_tokens
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):

        config_options = {
            "max_output_tokens": current_token_budget,
            "temperature": 0.2,
        }

        if json_mode:
            config_options["response_mime_type"] = "application/json"

        config = types.GenerateContentConfig(**config_options)

        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=config,
            )

            finish_reason = get_finish_reason(response)
            usage = getattr(response, "usage_metadata", None)

            print(
                f"\nGemini attempt: {attempt}/{MAX_ATTEMPTS}"
            )
            print(
                f"Output token budget: {current_token_budget}"
            )
            print(f"Finish reason: {finish_reason}")
            print(f"Token usage: {usage}")

            answer = extract_response_text(response)

            # Handle output-token limit.
            if finish_reason == "MAX_TOKENS":

                last_error = RuntimeError(
                    "Gemini stopped because it reached the output-token "
                    f"limit of {current_token_budget}."
                )

                if (
                    attempt < MAX_ATTEMPTS
                    and current_token_budget < MAX_OUTPUT_TOKEN_LIMIT
                ):

                    current_token_budget = min(
                        current_token_budget * 2,
                        MAX_OUTPUT_TOKEN_LIMIT,
                    )

                    print(
                        "Retrying Gemini with a larger token budget:",
                        current_token_budget,
                    )

                    continue

                raise last_error

            if answer:
                return answer

            last_error = RuntimeError(
                "Gemini returned an empty response. "
                f"Finish reason: {finish_reason}"
            )

        except Exception as error:

            last_error = error

            # IMPORTANT:
            # Do not retry when the daily quota is exhausted.
            if is_daily_quota_exhausted(error):

                print(
                    "\nGemini daily quota exhausted."
                )
                print(
                    "Stopping Gemini retries and switching to fallback."
                )

                raise RuntimeError(
                    "Gemini daily quota exhausted. "
                    "Use the configured fallback provider."
                ) from error

            # Handle token-limit failures separately.
            if (
                isinstance(error, RuntimeError)
                and "reached the output-token limit" in str(error)
            ):

                if attempt == MAX_ATTEMPTS:
                    break

                continue

            print(
                f"\nGemini attempt {attempt} failed: {error}"
            )

        # Retry temporary errors only.
        if attempt < MAX_ATTEMPTS:

            print("Retrying Gemini after 2 seconds...")
            time.sleep(2)

    raise RuntimeError(
        "Gemini failed to generate a complete response after "
        f"{MAX_ATTEMPTS} attempts: {last_error}"
    )