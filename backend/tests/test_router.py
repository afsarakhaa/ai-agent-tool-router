"""Unit tests for the routing logic and the math tool.

Run from the ``backend/`` directory: ``pytest``.
"""

import asyncio
import sys
from pathlib import Path

# Make the backend package importable regardless of the invocation directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from router import classify, classify_fallback
from tools import math_tool
from tools.weather import _extract_city


# --- Rule-based fallback classifier -----------------------------------------

@pytest.mark.parametrize(
    "query,expected",
    [
        ("What is 42 * 7?", "math"),
        ("Calculate 15% of 200", "math"),
        ("What's 2 to the power of 10?", "math"),
        ("100 / 4", "math"),
        ("compute the square root of 16", "math"),
        ("What's the weather in Tokyo?", "weather"),
        ("Will it rain tomorrow in Bali?", "weather"),
        ("Is it hot in Dubai?", "weather"),
        ("Who is the president of France?", "llm"),
        ("Explain what machine learning is", "llm"),
        ("I feel like going outside today", "llm"),
    ],
)
def test_classify_fallback(query, expected):
    assert classify_fallback(query) == expected


# --- Full classify(): LLM unavailable -> deterministic fallback -------------

def test_classify_falls_back_without_api_key(monkeypatch):
    # No OpenRouter key -> LLM classifier is skipped, rule-based path is used.
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    assert asyncio.run(classify("What is 9 * 9?")) == "math"
    assert asyncio.run(classify("weather in Paris")) == "weather"
    assert asyncio.run(classify("Tell me a fun fact")) == "llm"


# --- Math tool --------------------------------------------------------------

@pytest.mark.parametrize(
    "query,expected",
    [
        ("What is 42 * 7?", "42 * 7 = 294"),
        ("Calculate 15% of 200", "15% of 200 = 30"),
        ("What's 2 to the power of 10?", "2 ** 10 = 1024"),
        ("100 / 4", "100 / 4 = 25"),
        ("sqrt(16)", "sqrt(16) = 4"),
    ],
)
def test_math_tool_results(query, expected):
    assert math_tool.run(query) == expected


def test_math_tool_division_by_zero():
    assert math_tool.run("100 / 0") == "Cannot divide by zero."


def test_math_tool_no_expression():
    assert (
        math_tool.run("hello there friend")
        == "Could not extract a math expression from your query."
    )


@pytest.mark.parametrize("query", ["what is 17?", "the number 42", "100"])
def test_math_tool_rejects_bare_number(query):
    # A lone number is not a calculation -> evaluate() returns None so the API
    # can escalate to the LLM; run() surfaces the friendly message.
    assert math_tool.evaluate(query) is None
    assert math_tool.run(query) == "Could not extract a math expression from your query."


# --- Weather city extraction ------------------------------------------------

@pytest.mark.parametrize(
    "query,expected",
    [
        ("What's the weather in Tokyo?", "Tokyo"),
        ("Will it rain tomorrow in Bali?", "Bali"),
        ("weather in New York today", "New York"),
        # Non-preposition phrasings (previously fell back to the default city):
        ("how's chicago's weather?", "chicago"),
        ("Chicago weather", "Chicago"),
        ("weather Chicago", "Chicago"),
        # No location mentioned -> no city extracted:
        ("What's the weather today?", None),
        ("today's weather", None),
    ],
)
def test_extract_city(query, expected):
    assert _extract_city(query) == expected
