"""Weather Tool — current weather via the OpenWeatherMap API.

City extraction is LLM-first, mirroring the router's design, so the tool
understands any phrasing rather than fixed templates:

1. an LLM step extracts the location from the query ("how's Chicago's weather?",
   "what's it like in São Paulo", "weather where the Red Sox play");
2. a deterministic regex (preposition, then single-token-adjacent) is the
   no-API-key fallback used when the LLM is unavailable;
3. ``DEFAULT_CITY`` is the last resort when no location is found.

When no weather API key is configured (or the call fails), it returns a
clearly-labelled mock.
"""

import os
import re

import httpx

from tools import llm_tool

OWM_URL = "https://api.openweathermap.org/data/2.5/weather"

# "weather in Tokyo", "forecast for New York", "rain at Bali" (multi-word OK).
_CITY_RE = re.compile(r"\b(?:in|for|at|near)\s+([a-zA-Z][a-zA-Z .'\-]*)", re.IGNORECASE)
# "Chicago's weather", "Chicago weather" — single token directly before "weather".
_BEFORE_WEATHER_RE = re.compile(r"([a-zA-Z][a-zA-Z.\-]*)(?:'s)?\s+weather\b", re.IGNORECASE)
# "weather Chicago", "weather of Chicago" — single token directly after "weather".
_AFTER_WEATHER_RE = re.compile(r"\bweather\s+(?:of\s+)?([a-zA-Z][a-zA-Z.\-]*)", re.IGNORECASE)

# Trailing time/filler words that are not part of a city name.
_TRAILING = re.compile(
    r"\b(today|tomorrow|tonight|now|right now|currently|please|this (?:week|weekend|morning|afternoon|evening))\b.*$",
    re.IGNORECASE,
)

# Words that are never a city — so "the weather", "today's weather" yield nothing.
_STOPWORDS = {
    "the", "a", "an", "my", "your", "our", "this", "that", "today", "todays",
    "tomorrow", "tonight", "now", "current", "currently", "local", "is", "it",
    "what", "whats", "how", "hows", "like", "s", "there", "here",
}

_CITY_EXTRACT_SYSTEM = (
    "Extract the city or location from the user's weather question. "
    "Respond with ONLY the city name — no country, state, punctuation, or extra "
    "words. If no specific location is mentioned, respond with exactly: NONE"
)


def _clean(raw: str):
    """Normalize a captured city string, or return ``None`` if it isn't a city."""
    city = _TRAILING.sub("", raw)
    city = re.sub(r"\s+", " ", city).strip(" ?.!,'\"-")
    if not city or city.lower() in _STOPWORDS:
        return None
    return city


def _match_prepositional(query: str):
    """Reliable, multi-word capture: 'in/for/at/near X'."""
    match = _CITY_RE.search(query)
    return _clean(match.group(1)) if match else None


def _match_adjacent(query: str):
    """Single-token capture next to 'weather' (no-key fallback)."""
    for pattern in (_BEFORE_WEATHER_RE, _AFTER_WEATHER_RE):
        match = pattern.search(query)
        if match:
            city = _clean(match.group(1))
            if city:
                return city
    return None


def _extract_city(query: str):
    """Deterministic city extraction (preposition first, then adjacent)."""
    return _match_prepositional(query) or _match_adjacent(query)


async def _extract_city_llm(query: str):
    """LLM extraction for phrasings the preposition regex misses; ``None`` on failure."""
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
    # Keep only the city, dropping any ", Country" / ", State" the model adds.
    city = city.split(",")[0].strip()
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
    city = (
        await _extract_city_llm(query)     # primary: robust to any phrasing
        or _extract_city(query)            # deterministic no-key fallback
        or os.getenv("DEFAULT_CITY", "Jakarta")
    )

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
