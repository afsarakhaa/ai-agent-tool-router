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
from tools import math_tool, weather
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


# --- LLM-first extraction (understanding delegated to the LLM) ---------------
#
# These stub the LLM so the tests stay offline/deterministic. They verify the
# *wiring*: the LLM result is preferred, its output is sanitized, and the actual
# math is still done by SymPy (not the model).

def _fake_complete(reply):
    async def _complete(messages, **kwargs):
        return reply
    return _complete


def test_math_evaluate_llm_normalizes_then_sympy_computes(monkeypatch):
    # The LLM only rewrites the phrasing; SymPy does the arithmetic.
    monkeypatch.setattr(math_tool.llm_tool, "complete", _fake_complete("7 * 8"))
    assert asyncio.run(math_tool.evaluate_llm("what's seven times eight?")) == "7 * 8 = 56"


def test_math_evaluate_llm_rejects_non_math(monkeypatch):
    monkeypatch.setattr(math_tool.llm_tool, "complete", _fake_complete("NONE"))
    assert asyncio.run(math_tool.evaluate_llm("tell me a joke")) is None


def test_math_evaluate_llm_ignores_prose_and_injection(monkeypatch):
    # Even if the model talks back or returns names, the whitelist + restricted
    # SymPy namespace mean nothing unsafe runs and no bogus result is produced.
    for reply in ("The answer is 56", "__import__('os').system('ls')"):
        monkeypatch.setattr(math_tool.llm_tool, "complete", _fake_complete(reply))
        assert asyncio.run(math_tool.evaluate_llm("seven times eight")) is None


def test_weather_extraction_is_llm_first(monkeypatch):
    # With no weather API key, run() returns a labelled mock naming the city the
    # LLM extracted — proving the LLM path is primary, not the regex.
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    monkeypatch.setattr(weather.llm_tool, "complete", _fake_complete("Boston"))
    out = asyncio.run(weather.run("how's it looking where the Red Sox play?"))
    assert "Boston" in out


def test_weather_strips_country_from_llm_city(monkeypatch):
    # A "City, Country" answer is reduced to just the city before lookup.
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    monkeypatch.setattr(weather.llm_tool, "complete", _fake_complete("Tokyo, Japan"))
    out = asyncio.run(weather.run("weather over in tokyo"))
    assert "Tokyo" in out and "Japan" not in out


def test_weather_falls_back_to_default_when_no_city(monkeypatch):
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    monkeypatch.delenv("DEFAULT_CITY", raising=False)
    monkeypatch.setattr(weather.llm_tool, "complete", _fake_complete("NONE"))
    out = asyncio.run(weather.run("what's the weather like today?"))
    assert "Jakarta" in out
