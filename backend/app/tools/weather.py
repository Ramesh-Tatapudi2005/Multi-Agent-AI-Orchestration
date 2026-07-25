"""
Weather tool — fetches current weather using Open-Meteo API (free, no key needed).

WHY THIS FILE EXISTS:
    One of the three required agent tools. Uses the Open-Meteo geocoding
    and weather APIs to fetch real weather data for any city worldwide.
    No API key required — works out of the box.

RESPONSIBILITIES:
    - Accept a city name
    - Geocode the city to lat/lon using Open-Meteo
    - Fetch current weather data (temperature, humidity, wind, conditions)
    - Return structured weather information

COMMUNICATES WITH:
    - Open-Meteo Geocoding API (city → coordinates)
    - Open-Meteo Weather API (coordinates → weather data)
    - BaseTool (inherits interface)
    - Researcher agent (invoked by)

DESIGN DECISIONS:
    - Open-Meteo: free, reliable, no API key, structured JSON response
    - httpx for async HTTP requests (consistent with FastAPI ecosystem)
    - WMO weather codes mapped to human-readable descriptions
    - Timeout: 15 seconds per API call
"""

from __future__ import annotations

from typing import Any, ClassVar

import httpx
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.tools.base import BaseTool

logger = get_logger(__name__)

# WMO Weather Interpretation Codes (simplified)
WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherInput(BaseModel):
    """Validated input for the Weather tool."""

    city: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="City name to look up weather for",
        examples=["London", "New York", "Tokyo"],
    )


class WeatherTool(BaseTool):
    """Fetches current weather data using the free Open-Meteo API."""

    name: ClassVar[str] = "weather"
    description: ClassVar[str] = (
        "Get current weather information for a city. "
        "Returns temperature, humidity, wind speed, and conditions."
    )
    input_schema: ClassVar[type[BaseModel]] = WeatherInput
    timeout_seconds: ClassVar[int] = 15

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

    async def _execute(self, validated_input: BaseModel) -> dict[str, Any]:
        """
        Fetch weather for the specified city.

        Steps:
        1. Geocode city name to latitude/longitude
        2. Fetch current weather at those coordinates
        3. Map WMO weather code to human-readable description
        """
        city = validated_input.city  # type: ignore[attr-defined]

        async with httpx.AsyncClient(timeout=10.0) as client:
            # Step 1: Geocode
            geo_response = await client.get(
                self.GEOCODING_URL,
                params={"name": city, "count": 1, "language": "en"},
            )
            geo_response.raise_for_status()
            geo_data = geo_response.json()

            results = geo_data.get("results", [])
            if not results:
                return {
                    "error": f"City '{city}' not found",
                    "city": city,
                    "found": False,
                }

            location = results[0]
            lat = location["latitude"]
            lon = location["longitude"]
            resolved_name = location.get("name", city)
            country = location.get("country", "Unknown")

            # Step 2: Fetch weather
            weather_response = await client.get(
                self.WEATHER_URL,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current_weather": True,
                    "current": [
                        "temperature_2m",
                        "relative_humidity_2m",
                        "wind_speed_10m",
                        "weather_code",
                        "apparent_temperature",
                    ],
                },
            )
            weather_response.raise_for_status()
            weather_data = weather_response.json()

            current = weather_data.get("current", {})
            weather_code = current.get("weather_code", 0)
            conditions = WMO_CODES.get(weather_code, "Unknown")

            return {
                "found": True,
                "city": resolved_name,
                "country": country,
                "latitude": lat,
                "longitude": lon,
                "temperature_celsius": current.get("temperature_2m"),
                "apparent_temperature_celsius": current.get("apparent_temperature"),
                "humidity_percent": current.get("relative_humidity_2m"),
                "wind_speed_kmh": current.get("wind_speed_10m"),
                "weather_code": weather_code,
                "conditions": conditions,
            }
