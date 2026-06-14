"""Weather Tool — current weather via the OpenWeatherMap API.

Extracts a city from the query, calls OpenWeatherMap, and formats a
human-readable string. Falls back to a clearly-labelled mock response when
no API key is configured or the API is unavailable.
"""

import os
import re

import httpx

OWM_URL = "https://api.openweathermap.org/data/2.5/weather"

# "weather in Tokyo", "forecast for New York", "rain at Bali"
_CITY_RE = re.compile(r"\b(?:in|for|at|near)\s+([a-zA-Z][a-zA-Z .'\-]*)", re.IGNORECASE)
# Trailing time/filler words that are not part of a city name.
_TRAILING = re.compile(
    r"\b(today|tomorrow|tonight|now|right now|currently|please|this (?:week|weekend|morning|afternoon|evening))\b.*$",
    re.IGNORECASE,
)


def _extract_city(query: str):
    """Pull a city name out of the query, or ``None`` if none is mentioned."""
    match = _CITY_RE.search(query)
    if not match:
        return None
    city = _TRAILING.sub("", match.group(1))
    city = re.sub(r"\s+", " ", city).strip(" ?.!,'\"-")
    return city or None


def _mock(city: str) -> str:
    """Deterministic stand-in used when live weather is unavailable."""
    return (
        f"It's 27°C and partly cloudy in {city}. "
        "(mock data — set OPENWEATHER_API_KEY for live weather)"
    )


async def run(query: str) -> str:
    """Return a human-readable current-weather string for the query's city."""
    city = _extract_city(query) or os.getenv("DEFAULT_CITY", "Jakarta")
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
