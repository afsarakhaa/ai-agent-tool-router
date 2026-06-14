"""Intent classification.

Primary path: ask the LLM to classify the query as ``weather``, ``math``, or
``llm``. If the LLM is unavailable or returns something unexpected, fall back
to a deterministic rule-based classifier.
"""

import re

from tools import llm_tool

VALID_INTENTS = ("weather", "math", "llm")

_CLASSIFIER_SYSTEM = (
    "You are an intent classifier for an AI agent. Given a user query, respond "
    "with exactly one word: weather, math, or llm.\n"
    "Rules:\n"
    "- weather: any query about temperature, forecast, climate, or weather conditions\n"
    "- math: any query involving arithmetic, calculations, or numerical expressions\n"
    "- llm: all other general knowledge or open-ended questions\n"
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


def classify_fallback(query: str) -> str:
    """Rule-based classifier used when the LLM is unavailable."""
    q = query.lower()

    if any(keyword in q for keyword in _WEATHER_KEYWORDS):
        return "weather"

    if (
        any(keyword in q for keyword in _MATH_KEYWORDS)
        or _NUMERIC_EXPR.search(q)
        or _PERCENT.search(q)
    ):
        return "math"

    return "llm"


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


async def classify(query: str) -> str:
    """Classify a query's intent (LLM first, rule-based fallback)."""
    intent = await _classify_llm(query)
    if intent in VALID_INTENTS:
        return intent
    return classify_fallback(query)
