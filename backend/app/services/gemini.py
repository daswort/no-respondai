"""Gemini API client — supports both plain text and function calling."""

import logging
import time

from google import genai
from google.genai import errors as genai_errors

from app.config import settings

logger = logging.getLogger(__name__)

# Retry config for transient errors (503, 429, etc.)
MAX_RETRIES = 3
RETRY_BASE_DELAY = 2  # seconds


def _get_client() -> genai.Client:
    """Return a configured Gemini client."""
    return genai.Client(api_key=settings.gemini_api_key)


def _retry_with_backoff(fn, max_retries: int = MAX_RETRIES):
    """Execute fn with exponential backoff on transient errors."""
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except genai_errors.ServerError as e:
            if attempt == max_retries:
                raise
            delay = RETRY_BASE_DELAY * (2 ** attempt)
            logger.warning(
                "Gemini transient error (attempt %d/%d), retrying in %ds: %s",
                attempt + 1, max_retries, delay, e,
            )
            time.sleep(delay)
        except genai_errors.ClientError:
            raise  # Don't retry client errors (400, 404, etc.)


async def generate_response_with_system(
    system_prompt: str,
    conversation_history: list[dict],
) -> str:
    """Generate a response using Gemini with system instruction (no tools).

    Used for simple text-only responses.
    """
    client = _get_client()

    contents = []
    for msg in conversation_history:
        contents.append(
            genai.types.Content(
                role=msg["role"],
                parts=[genai.types.Part(text=p) for p in msg["parts"]],
            )
        )

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=contents,
        config=genai.types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.7,
            top_p=0.9,
            max_output_tokens=500,
        ),
    )

    return response.text.strip()


def generate_with_tools(
    system_prompt: str,
    conversation_history: list[dict],
    tools: list,
) -> str:
    """Generate a response using Gemini with automatic function calling.

    This is SYNCHRONOUS because google-genai auto function calling
    executes tool functions in the same thread. The caller should wrap
    this in asyncio.to_thread().

    Includes retry with exponential backoff for transient 503 errors.
    """
    client = _get_client()

    contents = []
    for msg in conversation_history:
        contents.append(
            genai.types.Content(
                role=msg["role"],
                parts=[genai.types.Part(text=p) for p in msg["parts"]],
            )
        )

    logger.info(
        "Calling Gemini model=%s with %d messages, %d tools",
        settings.gemini_model, len(contents), len(tools),
    )

    def _call():
        return client.models.generate_content(
            model=settings.gemini_model,
            contents=contents,
            config=genai.types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                top_p=0.9,
                max_output_tokens=1024,
                tools=tools,
                automatic_function_calling=genai.types.AutomaticFunctionCallingConfig(
                    disable=False,
                    maximum_remote_calls=10,
                ),
            ),
        )

    response = _retry_with_backoff(_call)

    # Log automatic function calling activity
    if hasattr(response, "automatic_function_calling_history"):
        afc_history = response.automatic_function_calling_history
        if afc_history:
            for i, content in enumerate(afc_history):
                for part in content.parts:
                    if hasattr(part, "function_call") and part.function_call:
                        logger.info(
                            "🔧 AFC round %d: called %s",
                            i, part.function_call.name,
                        )
                    if hasattr(part, "function_response") and part.function_response:
                        logger.info(
                            "🔧 AFC round %d: got response from %s",
                            i, part.function_response.name,
                        )
        else:
            logger.info("No automatic function calls were made")

    result = response.text.strip() if response.text else ""
    logger.info("Gemini final response (%d chars): %.200s", len(result), result)
    return result
