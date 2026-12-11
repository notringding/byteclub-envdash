from .api import get_json

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FIELDS = [
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "precipitation",
    "weather_code",
    "wind_speed_10m",
    "wind_gusts_10m",
]
CONDITIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    56: "Freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    66: "Freezing rain",
    67: "Heavy freezing rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Rain showers",
    81: "Heavy rain showers",
    82: "Violent rain showers",
    85: "Snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm with hail",
}


def geocode(name):
    data = get_json(GEOCODE_URL, params={
        "name": name,
        "count": 1,
        "language": "en",
        "format": "json",
    })
    results = data.get("results") or []
    if not results:
        raise ValueError(f"No place called '{name}' was found")
    place = results[0]
    return {
        "ip": None,
        "city": place.get("name"),
        "region": place.get("admin1"),
        "country": place.get("country"),
        "latitude": place.get("latitude"),
        "longitude": place.get("longitude"),
        "timezone": place.get("timezone"),
        "isp": None,
        "source": "Open-Meteo Geocoding",
    }


def current_weather(latitude, longitude):
    data = get_json(FORECAST_URL, params={
        "latitude": latitude,
        "longitude": longitude,
        "current": ",".join(FIELDS),
        "timezone": "auto",
    })
    now = data["current"]
    code = now.get("weather_code")
    return {
        "time": (now.get("time") or "").replace("T", " "),
        "temperature": now.get("temperature_2m"),
        "feels_like": now.get("apparent_temperature"),
        "humidity": now.get("relative_humidity_2m"),
        "precipitation": now.get("precipitation"),
        "wind_speed": now.get("wind_speed_10m"),
        "wind_gusts": now.get("wind_gusts_10m"),
        "code": code,
        "condition": CONDITIONS.get(code, "Unknown"),
    }
