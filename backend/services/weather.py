# backend/services/weather.py
import httpx
from datetime import date as _date
from typing import Optional

DEFAULT_CITY = "Berlin"
FORECAST_DAYS = 7  # Open-Meteo horizon we expose (0 = today, 6 = today+6)

# WMO Weather Codes mapping: (Description, Day Icon, Night Icon)
WMO_CODES = {
    0: ("Clear sky", "☀️", "🌙"),
    1: ("Mainly clear", "🌤️", "☁️"),
    2: ("Partly cloudy", "⛅", "☁️"),
    3: ("Overcast", "☁️", "☁️"),
    45: ("Foggy", "🌫️", "🌫️"),
    48: ("Depositing rime fog", "🌫️", "🌫️"),
    51: ("Light drizzle", "🌦️", "🌧️"),
    53: ("Moderate drizzle", "🌦️", "🌧️"),
    55: ("Dense drizzle", "🌧️", "🌧️"),
    56: ("Light freezing drizzle", "🌧️", "🌧️"),
    57: ("Dense freezing drizzle", "🌧️", "🌧️"),
    61: ("Slight rain", "🌧️", "🌧️"),
    63: ("Moderate rain", "🌧️", "🌧️"),
    65: ("Heavy rain", "🌧️", "🌧️"),
    66: ("Light freezing rain", "🌧️", "🌧️"),
    67: ("Heavy freezing rain", "🌧️", "🌧️"),
    71: ("Slight snow fall", "❄️", "❄️"),
    73: ("Moderate snow fall", "❄️", "❄️"),
    75: ("Heavy snow fall", "❄️", "❄️"),
    77: ("Snow grains", "❄️", "❄️"),
    80: ("Slight rain showers", "🌧️", "🌧️"),
    81: ("Moderate rain showers", "🌧️", "🌧️"),
    82: ("Violent rain showers", "⛈️", "⛈️"),
    85: ("Slight snow showers", "❄️", "❄️"),
    86: ("Heavy snow showers", "❄️", "❄️"),
    95: ("Thunderstorm", "⚡", "⚡"),
    96: ("Thunderstorm with slight hail", "⛈️", "⛈️"),
    99: ("Thunderstorm with heavy hail", "⛈️", "⛈️")
}

def interpret_wmo_code(code: int, is_day: int = 1) -> tuple:
    desc, day_ico, night_ico = WMO_CODES.get(code, ("Unknown conditions", "🌡️", "🌡️"))
    icon = day_ico if is_day == 1 else night_ico
    return desc, icon


def _label_day(day_entry: dict) -> str:
    try:
        d = _date.fromisoformat(day_entry["date"])
        return d.strftime("%A")
    except Exception:
        return day_entry.get("date", "that day")


def _build_weekly_summary(forecast: list, resolved_name: str) -> str:
    if not forecast:
        return f"I don't have weekly forecast data for {resolved_name}."

    warmest = max(forecast, key=lambda d: d["temp_max"])
    coldest = min(forecast, key=lambda d: d["temp_min"])
    rainy = [
        d for d in forecast
        if (d.get("precipitation_probability") or 0) >= 50 or d.get("precipitation", 0) >= 2
    ]

    parts = [
        f"Over the next {len(forecast)} days in {resolved_name}, "
        f"the warmest day looks like {_label_day(warmest)} at {warmest['temp_max']}°C, "
        f"and the coolest is {_label_day(coldest)}, dropping to {coldest['temp_min']}°C."
    ]
    if rainy:
        days_str = ", ".join(_label_day(d) for d in rainy)
        parts.append(f"Rain is most likely on {days_str}.")
    else:
        parts.append("No significant rain expected.")
    return " ".join(parts)


async def get_weather(city: Optional[str] = None, day_offset: int = 0, summary: bool = False) -> dict:
    if not city or not city.strip():
        city = DEFAULT_CITY

    try:
        day_offset = int(day_offset or 0)
    except (TypeError, ValueError):
        day_offset = 0
    if day_offset < 0:
        day_offset = 0
    if day_offset >= FORECAST_DAYS:
        return {
            "error": (
                f"I can only forecast up to {FORECAST_DAYS - 1} days ahead. "
                "Try asking about a closer day."
            )
        }

    city = city.strip()
    try:
        # 1. Geocode City Name using Open-Meteo Geocoding API
        async with httpx.AsyncClient() as client:
            geo_response = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": city, "count": 1, "language": "en", "format": "json"},
                timeout=10
            )
            geo_data = geo_response.json()

        results = geo_data.get("results")
        if not results:
            # Fallback to Berlin if target city not found
            if city.lower() != DEFAULT_CITY.lower():
                return await get_weather(DEFAULT_CITY, day_offset=day_offset, summary=summary)
            return {"error": f"Could not find coordinates for city: {city}"}

        match = results[0]
        lat = match["latitude"]
        lon = match["longitude"]
        resolved_name = match["name"]
        country = match.get("country", "")

        # 2. Fetch Weather from Open-Meteo Forecast API
        async with httpx.AsyncClient() as client:
            weather_response = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,weather_code,wind_speed_10m,precipitation",
                    "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                    "forecast_days": FORECAST_DAYS,
                    "timezone": "auto"
                },
                timeout=10
            )
            weather_data = weather_response.json()

        current = weather_data.get("current", {})
        daily = weather_data.get("daily", {})

        if not current or not daily:
            return {"error": "Weather data structure is invalid"}

        # Current details
        temp = round(current.get("temperature_2m", 0), 1)
        apparent_temp = round(current.get("apparent_temperature", 0), 1)
        humidity = current.get("relative_humidity_2m", 0)
        is_day = current.get("is_day", 1)
        weather_code = current.get("weather_code", 0)
        wind_speed = round(current.get("wind_speed_10m", 0), 1)

        desc, icon = interpret_wmo_code(weather_code, is_day)

        # Build the full forecast we got back (up to FORECAST_DAYS entries)
        forecast = []
        precip_prob = daily.get("precipitation_probability_max", []) or []
        for i in range(len(daily.get("time", []))):
            f_code = daily.get("weather_code", [])[i]
            f_desc, f_icon = interpret_wmo_code(f_code, 1)
            forecast.append({
                "date": daily.get("time", [])[i],
                "temp_max": round(daily.get("temperature_2m_max", [])[i], 1),
                "temp_min": round(daily.get("temperature_2m_min", [])[i], 1),
                "precipitation": round(daily.get("precipitation_sum", [])[i], 1),
                "precipitation_probability": (
                    precip_prob[i] if i < len(precip_prob) and precip_prob[i] is not None else None
                ),
                "description": f_desc,
                "icon": f_icon
            })

        # Spoken response depends on whether the user asked for a weekly summary,
        # a specific future day, or current conditions.
        if summary:
            spoken = _build_weekly_summary(forecast, resolved_name)
        elif day_offset == 0:
            spoken = (
                f"Currently in {resolved_name}, it is {temp}°C and {desc.lower()} {icon}. "
                f"It feels like {apparent_temp}°C. "
                f"Today's high will be {forecast[0]['temp_max']}°C with a low of {forecast[0]['temp_min']}°C."
            )
        else:
            if day_offset >= len(forecast):
                return {
                    "error": (
                        f"I only have forecast data for the next {len(forecast) - 1} days."
                    )
                }
            day = forecast[day_offset]
            try:
                day_dt = _date.fromisoformat(day["date"])
                weekday_name = day_dt.strftime("%A")
                pretty_date = day_dt.strftime("%B %-d")
            except Exception:
                weekday_name = "that day"
                pretty_date = day["date"]

            if day_offset == 1:
                when = "Tomorrow"
            elif day_offset == 2:
                when = f"The day after tomorrow ({weekday_name})"
            else:
                when = f"On {weekday_name}, {pretty_date}"

            spoken = (
                f"{when} in {resolved_name}, expect {day['description'].lower()} {day['icon']}, "
                f"with a high of {day['temp_max']}°C and a low of {day['temp_min']}°C."
            )
            prob = day.get("precipitation_probability")
            if prob is not None and prob >= 30:
                spoken += f" Around {prob}% chance of precipitation."
            elif day["precipitation"] > 0:
                spoken += f" About {day['precipitation']}mm of precipitation expected."

        return {
            "city": resolved_name,
            "country": country,
            "latitude": lat,
            "longitude": lon,
            "temp": temp,
            "apparent_temp": apparent_temp,
            "humidity": humidity,
            "is_day": bool(is_day),
            "wind_speed": wind_speed,
            "description": desc,
            "icon": icon,
            "forecast": forecast,
            "requested_day_offset": day_offset,
            "spoken": spoken
        }

    except Exception as e:
        return {"error": f"Failed to get weather data: {str(e)}"}
