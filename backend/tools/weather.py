"""Weather Tool — current weather via the OpenWeatherMap API.

City extraction is layered, mirroring the router's LLM-first / rule-fallback
design:

1. a deterministic regex that handles the common shapes — "weather in X",
   "X's weather", "X weather", and "weather X";
2. an LLM-based fallback for less direct phrasings the regex can't catch.

If neither finds a location, it falls back to ``DEFAULT_CITY``. When no API key
is configured (or the API call fails), it returns a clearly-labelled mock.
"""

import os
import re

import httpx

from tools import llm_tool

OWM_URL = "https://api.openweathermap.org/data/2.5/weather"

# "weather in Tokyo", "forecast for New York", "rain at Bali"
_CITY_RE = re.compile(r"\b(?:in|for|at|near)\s+([a-zA-Z][a-zA-Z .'\-]*)", re.IGNORECASE)
# "Chicago's weather", "Chicago weather" — a city placed right before "weather"
_BEFORE_WEATHER_RE = re.compile(r"([a-zA-Z][a-zA-Z.\-]*)(?:'s)?\s+weather\b", re.IGNORECASE)
# "weather Chicago", "weather of Chicago" — a city placed right after "weather"
_AFTER_WEATHER_RE = re.compile(r"\bweather\s+(?:of\s+)?([a-zA-Z][a-zA-Z.\-]*)", re.IGNORECASE)

# Trailing time/filler words that are not part of a city name.
_TRAILING = re.compile(
    r"\b(today|tomorrow|tonight|now|right now|currently|please|this (?:week|weekend|morning|afternoon|evening))\b.*$",
    re.IGNORECASE,
)

# Words that are never a city — so "the weather", "today's weather" extract nothing.
_STOPWORDS = {
    "the", "a", "an", "my", "your", "our", "this", "that", "today", "todays",
    "tomorrow", "tonight", "now", "current", "currently", "local", "is", "it",
    "what", "whats", "how", "hows", "like", "s", "there", "here",
}

_CITY_EXTRACT_SYSTEM = (
    "Extract the city or location name from the user's weather question. "
    "Respond with ONLY the location name, nothing else. "
    "If no specific location is mentioned, respond with exactly: NONE"
)


def _clean(raw: str):
    """Normalize a captured city string, or return ``None`` if it isn't a city."""
    city = _TRAILING.sub("", raw)
    city = re.sub(r"\s+", " ", city).strip(" ?.!,'\"-")
    if not city or city.lower() in _STOPWORDS:
        return None
    return city


def _extract_city(query: str):
    """Pull a city from the query with deterministic patterns, or ``None``.

    Tries, in order: "in/for/at/near X" -> "X('s) weather" -> "weather X".
    """
    for pattern in (_CITY_RE, _BEFORE_WEATHER_RE, _AFTER_WEATHER_RE):
        match = pattern.search(query)
        if match:
            city = _clean(match.group(1))
            if city:
                return city
    return None


async def _extract_city_llm(query: str):
    """LLM fallback for phrasings the regex misses; ``None`` on any failure."""
    try:
        raw = await llm_tool.complete(
            [
                {"role": "system", "content": _CITY_EXTRACT_SYSTEM},
                {"role": "user", "content": query},
            ],
            temperature=0,
            max_tokens=12,
        )
    except (llm_tool.LLMUnavailable, httpx.HTTPError, KeyError, IndexError, ValueError):
        return None
    city = raw.strip().strip(".'\"").strip()
    # Reject empty / explicit "NONE" / sentence-like replies.
    if not city or city.upper() == "NONE" or len(city) > 40 or "\n" in city:
        return None
    return city


def _mock(city: str) -> str:
    """Deterministic stand-in used when live weather is unavailable."""
    return (
        f"It's 27°C and partly cloudy in {city}. "
        "(mock data — set OPENWEATHER_API_KEY for live weather)"
    )


async def run(query: str) -> str:
    """Return a human-readable current-weather string for the query's city."""
    city = _extract_city(query) or await _extract_city_llm(query)
    city = city or os.getenv("DEFAULT_CITY", "Jakarta")

    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if not api_key:
        return _mock(city)

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                OWM_URL,
                params={"q": city, "appid": api_key, "units": "metric"},
            )
        if resp.status_code == 404:
            return (
                f"Could not find weather data for '{city}'. "
                "Please check the city name."
            )
        resp.raise_for_status()
        data = resp.json()
        temp = round(data["main"]["temp"])
        description = data["weather"][0]["description"]
        name = data.get("name", city)
        return f"It's {temp}°C and {description} in {name}."
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        # Network/parse failure: degrade gracefully to a labelled mock.
        return _mock(city)
