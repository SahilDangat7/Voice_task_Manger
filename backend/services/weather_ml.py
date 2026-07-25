import httpx
import statistics
from datetime import datetime, date, timedelta
from typing import Optional

HISTORICAL_BASE = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_BASE = "https://api.open-meteo.com/v1/forecast"
GEOCODE_BASE = "https://geocoding-api.open-meteo.com/api/v1/search"


async def _geocode(city: str) -> Optional[dict]:
    if not city or not city.strip():
        city = "Berlin"
    async with httpx.AsyncClient() as client:
        r = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=10
        )
        data = r.json()
    results = data.get("results", [])
    if not results:
        return None
    return results[0]


async def _get_forecast_raw(lat: float, lon: float) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.get(FORECAST_BASE, params={
            "latitude": lat,
            "longitude": lon,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,weather_code",
            "forecast_days": 7,
            "timezone": "auto"
        }, timeout=10)
    return r.json()


async def _get_historical_raw(lat: float, lon: float, start: str, end: str) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.get(HISTORICAL_BASE, params={
            "latitude": lat,
            "longitude": lon,
            "start_date": start,
            "end_date": end,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "auto"
        }, timeout=15)
    return r.json()


# ─── OPTION A: Forecast Intelligence ──────────────────────────────────────────

async def best_day_this_week(city: Optional[str] = None) -> dict:
    try:
        geo = await _geocode(city or "Berlin")
        if not geo:
            return {"error": f"Could not find {city}"}
        lat, lon = geo["latitude"], geo["longitude"]
        name = geo.get("name", city)

        data = await _get_forecast_raw(lat, lon)
        daily = data.get("daily", {})
        dates = daily.get("time", [])
        t_max = daily.get("temperature_2m_max", [])
        t_min = daily.get("temperature_2m_min", [])
        precip_prob = daily.get("precipitation_probability_max", [])
        wind = daily.get("wind_speed_10m_max", [])

        scores = []
        for i in range(len(dates)):
            temp_score = min((t_max[i] - 10) / 20, 1) * 40 if t_max[i] else 0
            rain_score = max(0, (1 - (precip_prob[i] or 0) / 100)) * 40
            wind_score = max(0, (1 - (wind[i] or 0) / 50)) * 20
            score = temp_score + rain_score + wind_score
            scores.append({
                "date": dates[i],
                "score": round(score, 1),
                "temp_max": t_max[i],
                "temp_min": t_min[i],
                "precip_prob": precip_prob[i],
                "wind": wind[i],
            })

        best = max(scores, key=lambda x: x["score"])
        best_dt = datetime.strptime(best["date"], "%Y-%m-%d")
        weekday = best_dt.strftime("%A")

        spoken = (
            f"The best day to go outside in {name} this week is {weekday}, {best_dt.strftime('%B %-d')}. "
            f"Expect a high of {best['temp_max']}°C with only {best['precip_prob']}% chance of rain."
        )

        return {
            "city": name,
            "best_day": best,
            "all_days": scores,
            "spoken": spoken
        }
    except Exception as e:
        return {"error": str(e)}


async def rain_this_weekend(city: Optional[str] = None) -> dict:
    try:
        geo = await _geocode(city or "Berlin")
        if not geo:
            return {"error": f"Could not find {city}"}
        lat, lon = geo["latitude"], geo["longitude"]
        name = geo.get("name", city)

        data = await _get_forecast_raw(lat, lon)
        daily = data.get("daily", {})
        dates = daily.get("time", [])
        precip_prob = daily.get("precipitation_probability_max", [])
        precip_sum = daily.get("precipitation_sum", [])
        t_max = daily.get("temperature_2m_max", [])

        weekend = []
        for i, d in enumerate(dates):
            dt = datetime.strptime(d, "%Y-%m-%d")
            if dt.weekday() in (5, 6):
                weekend.append({
                    "date": d,
                    "day": dt.strftime("%A"),
                    "precip_prob": precip_prob[i] if i < len(precip_prob) else 0,
                    "precip_mm": precip_sum[i] if i < len(precip_sum) else 0,
                    "temp_max": t_max[i] if i < len(t_max) else None,
                })

        if not weekend:
            return {"error": "No weekend days found in forecast window"}

        avg_prob = statistics.mean([d["precip_prob"] or 0 for d in weekend])

        if avg_prob >= 60:
            outlook = "yes, expect rain"
            spoken = f"It looks like a wet weekend in {name}. "
        elif avg_prob >= 30:
            outlook = "possibly"
            spoken = f"There's a chance of rain in {name} this weekend. "
        else:
            outlook = "no rain expected"
            spoken = f"Good news — the weekend in {name} looks mostly dry. "

        for d in weekend:
            spoken += f"{d['day']}: {d['temp_max']}°C, {d['precip_prob']}% rain chance. "

        return {
            "city": name,
            "weekend": weekend,
            "avg_rain_probability": round(avg_prob, 1),
            "outlook": outlook,
            "spoken": spoken.strip()
        }
    except Exception as e:
        return {"error": str(e)}


async def week_temperature_trend(city: Optional[str] = None) -> dict:
    try:
        geo = await _geocode(city or "Berlin")
        if not geo:
            return {"error": f"Could not find {city}"}
        lat, lon = geo["latitude"], geo["longitude"]
        name = geo.get("name", city)

        data = await _get_forecast_raw(lat, lon)
        daily = data.get("daily", {})
        t_max = daily.get("temperature_2m_max", [])
        dates = daily.get("time", [])

        if len(t_max) < 3:
            return {"error": "Not enough forecast data"}

        n = len(t_max)
        x_mean = (n - 1) / 2
        y_mean = statistics.mean(t_max)
        slope = sum((i - x_mean) * (t_max[i] - y_mean) for i in range(n)) / \
                sum((i - x_mean) ** 2 for i in range(n))

        first_half = statistics.mean(t_max[:3])
        last_half = statistics.mean(t_max[-3:])
        delta = round(last_half - first_half, 1)

        if slope > 0.5:
            trend = "warming"
            spoken = f"Temperatures in {name} are rising this week — up about {abs(delta)}°C by the weekend."
        elif slope < -0.5:
            trend = "cooling"
            spoken = f"Temperatures in {name} are dropping this week — down about {abs(delta)}°C by the weekend."
        else:
            trend = "stable"
            spoken = f"Temperatures in {name} are staying fairly stable this week, hovering around {round(y_mean, 1)}°C."

        return {
            "city": name,
            "trend": trend,
            "slope": round(slope, 2),
            "delta": delta,
            "avg_temp": round(y_mean, 1),
            "daily_highs": [{"date": dates[i], "temp": t_max[i]} for i in range(n)],
            "spoken": spoken
        }
    except Exception as e:
        return {"error": str(e)}


# ─── OPTION C: Historical Intelligence ────────────────────────────────────────

async def compare_to_historical(city: Optional[str] = None) -> dict:
    try:
        geo = await _geocode(city or "Berlin")
        if not geo:
            return {"error": f"Could not find {city}"}
        lat, lon = geo["latitude"], geo["longitude"]
        name = geo.get("name", city)

        today = date.today()
        month = today.month
        day = today.day

        # Get current conditions
        forecast = await _get_forecast_raw(lat, lon)
        current_max = forecast.get("daily", {}).get("temperature_2m_max", [None])[0]

        # Build 30-year historical window for same month
        years = range(today.year - 30, today.year)
        temps = []

        # Batch: pull 5 years at a time to avoid timeout
        batch_size = 5
        year_list = list(years)
        for i in range(0, len(year_list), batch_size):
            batch = year_list[i:i + batch_size]
            start = f"{batch[0]}-{month:02d}-01"
            last_day = 28 if month == 2 else (30 if month in (4,6,9,11) else 31)
            end = f"{batch[-1]}-{month:02d}-{last_day}"
            hist = await _get_historical_raw(lat, lon, start, end)
            t_list = hist.get("daily", {}).get("temperature_2m_max", [])
            temps.extend([t for t in t_list if t is not None])

        if not temps:
            return {"error": "Could not fetch historical data"}

        hist_mean = statistics.mean(temps)
        hist_stdev = statistics.stdev(temps) if len(temps) > 1 else 1
        diff = round((current_max or hist_mean) - hist_mean, 1)

        # Percentile rank
        rank = sum(1 for t in temps if t < current_max) / len(temps) * 100 if current_max else 50

        if diff > 3:
            assessment = "significantly warmer than usual"
        elif diff > 1:
            assessment = "slightly warmer than usual"
        elif diff < -3:
            assessment = "significantly colder than usual"
        elif diff < -1:
            assessment = "slightly colder than usual"
        else:
            assessment = "about normal"

        month_name = today.strftime("%B")
        spoken = (
            f"Today's high of {current_max}°C in {name} is {assessment} for {month_name}. "
            f"The 30-year average for this time of year is {round(hist_mean, 1)}°C. "
            f"Today is warmer than {round(rank)}% of days on record for this month."
        )

        return {
            "city": name,
            "current_max": current_max,
            "historical_mean": round(hist_mean, 1),
            "historical_stdev": round(hist_stdev, 1),
            "difference": diff,
            "percentile": round(rank),
            "assessment": assessment,
            "spoken": spoken
        }
    except Exception as e:
        return {"error": str(e)}


async def typical_weather_for_month(city: Optional[str] = None, month: Optional[int] = None) -> dict:
    try:
        geo = await _geocode(city or "Berlin")
        if not geo:
            return {"error": f"Could not find {city}"}
        lat, lon = geo["latitude"], geo["longitude"]
        name = geo.get("name", city)

        target_month = month or date.today().month
        today = date.today()

        start = f"{today.year - 10}-{target_month:02d}-01"
        last_day = 28 if target_month == 2 else (30 if target_month in (4,6,9,11) else 31)
        end = f"{today.year - 1}-{target_month:02d}-{last_day}"

        hist = await _get_historical_raw(lat, lon, start, end)
        daily = hist.get("daily", {})
        t_max = [t for t in daily.get("temperature_2m_max", []) if t is not None]
        t_min = [t for t in daily.get("temperature_2m_min", []) if t is not None]
        precip = [p for p in daily.get("precipitation_sum", []) if p is not None]

        if not t_max:
            return {"error": "No historical data found"}

        avg_max = round(statistics.mean(t_max), 1)
        avg_min = round(statistics.mean(t_min), 1) if t_min else None
        avg_precip = round(statistics.mean(precip), 1) if precip else None
        rainy_days = round(sum(1 for p in precip if p > 1) / max(len(precip) / 30, 1))

        month_name = date(2000, target_month, 1).strftime("%B")
        spoken = (
            f"In {name}, {month_name} typically sees highs around {avg_max}°C "
            f"and lows around {avg_min}°C. "
            f"Expect about {rainy_days} rainy days during the month "
            f"with average daily rainfall of {avg_precip}mm."
        )

        return {
            "city": name,
            "month": month_name,
            "avg_max": avg_max,
            "avg_min": avg_min,
            "avg_daily_precip": avg_precip,
            "typical_rainy_days": rainy_days,
            "sample_size_days": len(t_max),
            "spoken": spoken
        }
    except Exception as e:
        return {"error": str(e)}