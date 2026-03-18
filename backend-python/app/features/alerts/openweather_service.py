import httpx
from fastapi import HTTPException

from app.core.config import settings


def saffir_category_from_wind_ms(wind_speed_ms: float) -> int:
    kmh = wind_speed_ms * 3.6
    if kmh >= 252:
        return 5
    if kmh >= 209:
        return 4
    if kmh >= 178:
        return 3
    if kmh >= 154:
        return 2
    if kmh >= 119:
        return 1
    return 0


async def fetch_onecall_alerts(lat: float, lon: float, exclude: str | None = None):
    params = {
        "lat": lat,
        "lon": lon,
        "appid": settings.OPENWEATHER_API_KEY,
        "units": "metric",
        "lang": "es",
    }
    if exclude:
        params["exclude"] = exclude

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                "https://api.openweathermap.org/data/3.0/onecall",
                params=params,
            )
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"OpenWeather error: {detail}",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Error contacting OpenWeather") from exc

    current = data.get("current", {})
    weather_list = current.get("weather", [])
    first_weather = weather_list[0] if weather_list else {}

    wind_speed = float(current.get("wind_speed", 0.0) or 0.0)
    risk_level = saffir_category_from_wind_ms(wind_speed)
    openweather_alerts = data.get("alerts", []) or []

    return {
        "location": {
            "lat": lat,
            "lon": lon,
            "timezone": data.get("timezone", "UTC"),
            "timezone_offset": int(data.get("timezone_offset", 0) or 0),
        },
        "current": {
            "temperature": float(current.get("temp", 0.0) or 0.0),
            "humidity": int(current.get("humidity", 0) or 0),
            "pressure": int(current.get("pressure", 0) or 0),
            "wind_speed": wind_speed,
            "wind_deg": int(current.get("wind_deg", 0) or 0),
            "weather": str(first_weather.get("main", "")),
            "description": str(first_weather.get("description", "")),
        },
        "risk_level": risk_level,
        "alerts": [
            {
                "sender_name": alert.get("sender_name", ""),
                "event": alert.get("event", ""),
                "start": int(alert.get("start", 0) or 0),
                "end": int(alert.get("end", 0) or 0),
                "description": alert.get("description", ""),
                "tags": alert.get("tags", []) or [],
            }
            for alert in openweather_alerts
        ],
        "alerts_count": len(openweather_alerts),
        "has_alerts": len(openweather_alerts) > 0,
    }
