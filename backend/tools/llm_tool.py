"""LLM Tool — open-ended answers via the OpenRouter API.

Exposes:
- ``complete(messages, ...)`` — a thin chat-completions wrapper reused by the
  router for LLM-based intent classification.
- ``run(query)`` — answers a user's general question, with a single retry on
  an empty response and graceful error handling.
"""

import os

import httpx

# Fixed OpenRouter endpoint — a stable third-party URL, not deployment-specific,
# so it lives in code as a named constant rather than in the environment.
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
# Fallback model used only when OPENROUTER_MODEL is unset; the env var is the
# source of truth (see ``complete`` below). Keep this a valid, current id.
DEFAULT_MODEL = "google/gemini-2.5-flash-lite"

SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer the user's question concisely and "
    "accurately. If you are unsure, say so."
)


class LLMUnavailable(Exception):
    """Raised when the LLM cannot be reached (e.g. no API key configured)."""


async def complete(messages, *, temperature: float = 0.7, max_tokens: int = 512) -> str:
    """Call OpenRouter chat completions and return the message content.

    Raises ``LLMUnavailable`` if no API key is set; propagates ``httpx`` errors
    so callers can decide how to degrade.
    """
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise LLMUnavailable("OPENROUTER_API_KEY is not set")

    model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        # Optional attribution headers recommended by OpenRouter.
        "HTTP-Referer": "http://localhost",
        "X-Title": "AI Agent Tool Router",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(OPENROUTER_URL, headers=headers, json=payload)
    resp.raise_for_status()
    data = resp.json()
    return (data["choices"][0]["message"]["content"] or "").strip()


async def run(query: str) -> str:
    """Answer an open-ended question using the LLM."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query},
    ]
    try:
        answer = await complete(messages)
        if not answer:  # retry once on an empty response
            answer = await complete(messages)
        if not answer:
            return "I couldn't process your question right now. Please try again."
        return answer
    except LLMUnavailable:
        return (
            "The LLM tool is not configured. Set OPENROUTER_API_KEY in your "
            ".env to enable open-ended answers."
        )
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        return "I couldn't process your question right now. Please try again."
