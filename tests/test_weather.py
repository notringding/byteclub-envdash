import unittest
from unittest.mock import patch

from envdash.weather import current_weather, geocode

FORECAST = {
    "current": {
        "time": "2026-12-10T14:00",
        "temperature_2m": 30.2,
        "apparent_temperature": 34.5,
        "relative_humidity_2m": 66,
        "precipitation": 0.4,
        "weather_code": 61,
        "wind_speed_10m": 12.5,
        "wind_gusts_10m": 25.9,
    }
}


@patch("envdash.weather.get_json")
class WeatherTest(unittest.TestCase):
    def test_geocode(self, get_json):
        get_json.return_value = {"results": [{
            "name": "Manila", "admin1": "Metro Manila", "country": "Philippines",
            "latitude": 14.6, "longitude": 120.98, "timezone": "Asia/Manila",
        }]}
        loc = geocode("Manila")
        self.assertEqual(loc["city"], "Manila")
        self.assertEqual(loc["latitude"], 14.6)
        self.assertIsNone(loc["ip"])

    def test_geocode_not_found(self, get_json):
        get_json.return_value = {"generationtime_ms": 0.2}
        with self.assertRaisesRegex(ValueError, "No place"):
            geocode("Nowhereville")

    def test_current_weather(self, get_json):
        get_json.return_value = FORECAST
        w = current_weather(14.6, 120.98)
        self.assertEqual(w["temperature"], 30.2)
        self.assertEqual(w["feels_like"], 34.5)
        self.assertEqual(w["condition"], "Light rain")
        self.assertEqual(w["time"], "2026-12-10 14:00")
        params = get_json.call_args.kwargs["params"]
        self.assertEqual(params["latitude"], 14.6)
        self.assertIn("weather_code", params["current"])

    def test_unknown_weather_code(self, get_json):
        get_json.return_value = {"current": {**FORECAST["current"], "weather_code": 42}}
        self.assertEqual(current_weather(0, 0)["condition"], "Unknown")
