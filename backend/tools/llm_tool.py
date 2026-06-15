"""LLM Tool — open-ended answers via the OpenRouter API.

Exposes:
- ``complete(messages, ...)`` — a thin chat-completions wrapper reused by the
  router for LLM-based intent classification.
- ``run(query)`` — answers a user's general question (single retry on an empty
  response, graceful error handling).
- ``stream(messages, ...)`` / ``stream_run(query)`` — token-by-token streaming
  used by the streaming mode of ``POST /query`` (``"stream": true``) for the
  live-typing effect.
"""

import json
import os

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
# Fallback model used only when OPENROUTER_MODEL is unset; the env var is the
# source of truth. Keep this a valid, current id.
DEFAULT_MODEL = "google/gemini-2.5-flash-lite"

SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer the user's question concisely and "
    "accurately. If you are unsure, say so."
)

_EMPTY_REPLY = "I couldn't process your question right now. Please try again."
_NOT_CONFIGURED = (
    "The LLM tool is not configured. Set OPENROUTER_API_KEY in your .env to "
    "enable open-ended answers."
)


class LLMUnavailable(Exception):
    """Raised when the LLM cannot be reached (e.g. no API key configured)."""


def _model() -> str:
    return os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def _require_key() -> str:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise LLMUnavailable("OPENROUTER_API_KEY is not set")
    return api_key


def _headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        # Optional attribution headers recommended by OpenRouter.
        "HTTP-Referer": "http://localhost",
        "X-Title": "AI Agent Tool Router",
    }


async def complete(messages, *, temperature: float = 0.7, max_tokens: int = 512) -> str:
    """Call OpenRouter chat completions and return the message content.

    Raises ``LLMUnavailable`` if no API key is set; propagates ``httpx`` errors
    so callers can decide how to degrade.
    """
    api_key = _require_key()
    payload = {
        "model": _model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(OPENROUTER_URL, headers=_headers(api_key), json=payload)
    resp.raise_for_status()
    data = resp.json()
    return (data["choices"][0]["message"]["content"] or "").strip()


async def stream(messages, *, temperature: float = 0.7, max_tokens: int = 512):
    """Yield content deltas from OpenRouter as they arrive (SSE stream).

    Raises ``LLMUnavailable`` if no API key is set; propagates ``httpx`` errors.
    """
    api_key = _require_key()
    payload = {
        "model": _model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
    }
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream(
            "POST", OPENROUTER_URL, headers=_headers(api_key), json=payload
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue  # skip blank lines and SSE keep-alive comments
                data = line[len("data:"):].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content")
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
                if delta:
                    yield delta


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
        return answer or _EMPTY_REPLY
    except LLMUnavailable:
        return _NOT_CONFIGURED
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        return _EMPTY_REPLY


async def stream_run(query: str):
    """Stream an open-ended answer token-by-token, degrading gracefully."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query},
    ]
    produced = False
    try:
        async for token in stream(messages):
            produced = True
            yield token
    except LLMUnavailable:
        yield _NOT_CONFIGURED
        return
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        if not produced:
            yield _EMPTY_REPLY
        return
    if not produced:
        yield _EMPTY_REPLY
