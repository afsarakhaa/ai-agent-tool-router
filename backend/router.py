"""Intent classification.

Primary path: ask the LLM to classify the query as ``weather``, ``math``, or
``llm``. If the LLM is unavailable or returns something unexpected, fall back
to a deterministic rule-based classifier.

``route()`` returns the chosen intent together with a short, human-readable
reason for the choice (surfaced in the API and UI). ``classify()`` is kept as
a thin, intent-only wrapper.
"""

import re
from dataclasses import dataclass

from tools import llm_tool

VALID_INTENTS = ("weather", "math", "llm")

_CLASSIFIER_SYSTEM = (
    "You are an intent classifier for an AI agent. Read the user's query and "
    "respond with exactly one word — weather, math, or llm — based on what the "
    "user wants, regardless of how it is phrased.\n"
    "- weather: current conditions, temperature, forecast, climate, rain, etc. "
    'for a place (e.g. "is it chilly in Oslo", "do I need an umbrella in '
    'London", "how is it looking outside in Cairo").\n'
    "- math: anything needing a calculation or evaluating a numeric expression "
    '(e.g. "what is 12 times 9", "half of 50", "15 percent of 200").\n'
    "- llm: every other general-knowledge, explanatory, or open-ended question.\n"
    "Respond with only the single word, nothing else."
)

# A numeric expression like "42 * 7", "2 ** 10", "100 / 4", "10 % 3".
_NUMERIC_EXPR = re.compile(r"\d+(?:\.\d+)?\s*(?:\*\*|\^|[+\-*/%])\s*\d+(?:\.\d+)?")
_PERCENT = re.compile(r"\d+(?:\.\d+)?\s*%")

_WEATHER_KEYWORDS = (
    "weather", "temperature", "forecast", "rain", "raining", "sunny", "cloudy",
    "cold", "hot", "climate", "humid", "humidity", "snow", "snowing", "wind",
    "windy", "storm",
)
_MATH_KEYWORDS = (
    "calculate", "compute", "evaluate", "plus", "minus", "times",
    "multiplied", "divided", "squared", "cubed", "sqrt", "square root",
    "modulo", "percent", "power of",
)


@dataclass
class Routing:
    """The chosen tool plus a short, human-readable reason for the choice."""

    intent: str
    reasoning: str


def _fallback_routing(query: str) -> Routing:
    """Rule-based classification, using the matched signal as the explanation."""
    q = query.lower()

    for keyword in _WEATHER_KEYWORDS:
        if keyword in q:
            return Routing("weather", f"Matched the weather keyword “{keyword}”.")

    for keyword in _MATH_KEYWORDS:
        if keyword in q:
            return Routing("math", f"Matched the math keyword “{keyword}”.")
    if _NUMERIC_EXPR.search(q):
        return Routing("math", "Detected a numeric expression.")
    if _PERCENT.search(q):
        return Routing("math", "Detected a percentage.")

    return Routing("llm", "General question — no math or weather signals detected.")


def classify_fallback(query: str) -> str:
    """Rule-based classifier used when the LLM is unavailable."""
    return _fallback_routing(query).intent


async def _classify_llm(query: str):
    """Ask the LLM for an intent; return a valid intent or ``None``."""
    messages = [
        {"role": "system", "content": _CLASSIFIER_SYSTEM},
        {"role": "user", "content": f'Query: "{query}"\nAnswer:'},
    ]
    try:
        raw = await llm_tool.complete(messages, temperature=0, max_tokens=5)
    except llm_tool.LLMUnavailable:
        return None
    except Exception:
        # Any transport/parse error -> let the caller fall back.
        return None

    word = re.sub(r"[^a-z]", "", raw.lower())
    for intent in VALID_INTENTS:
        if intent in word:
            return intent
    return None


async def route(query: str) -> Routing:
    """Classify a query's intent (LLM first, rule-based fallback) with a reason."""
    intent = await _classify_llm(query)
    if intent in VALID_INTENTS:
        signal = _fallback_routing(query)
        # If the deterministic signal agrees, surface the concrete reason;
        # otherwise note that the language model made the call.
        if signal.intent == intent:
            return Routing(intent, signal.reasoning)
        return Routing(intent, f"Identified as a {intent} query by the language model.")
    return _fallback_routing(query)


async def classify(query: str) -> str:
    """Classify a query's intent (LLM first, rule-based fallback)."""
    return (await route(query)).intent
