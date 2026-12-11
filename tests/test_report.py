import unittest
from unittest.mock import patch

from envdash.device import DeviceError
from envdash.report import assess, build_report, place_name, to_markdown
from tests.helpers import DEVICE, LOCATION, WEATHER


class AssessTest(unittest.TestCase):
    def test_clear_weather(self):
        status, advice = assess(WEATHER)
        self.assertEqual(status, "GO")
        self.assertEqual(len(advice), 1)

    def test_thunderstorm(self):
        self.assertEqual(assess({**WEATHER, "code": 95})[0], "HOLD")

    def test_strong_gusts(self):
        self.assertEqual(assess({**WEATHER, "wind_gusts": 75})[0], "HOLD")

    def test_rain(self):
        status, advice = assess({**WEATHER, "code": 63})
        self.assertEqual(status, "CAUTION")
        self.assertIn("Rain", advice[0])

    def test_heavy_rain_by_amount(self):
        status, advice = assess({**WEATHER, "precipitation": 9.0})
        self.assertEqual(status, "CAUTION")
        self.assertIn("Heavy rain", advice[0])

    def test_highest_level_wins(self):
        status, advice = assess({**WEATHER, "code": 95, "temperature": 36})
        self.assertEqual(status, "HOLD")
        self.assertEqual(len(advice), 2)

    def test_interface_down(self):
        down_iface = {
            "name": "GigabitEthernet3",
            "description": "",
            "ipv4": "",
            "admin": "up",
            "oper": "down",
        }
        device = {**DEVICE, "interfaces": DEVICE["interfaces"] + [down_iface]}
        status, advice = assess(WEATHER, device)
        self.assertEqual(status, "CAUTION")
        self.assertIn("GigabitEthernet3", advice[0])
        self.assertNotIn("GigabitEthernet2", advice[0])


class PlaceNameTest(unittest.TestCase):
    def test_skips_repeats_and_blanks(self):
        sg = {"city": "Singapore", "region": "Singapore", "country": "Singapore"}
        self.assertEqual(place_name(sg), "Singapore")
        self.assertEqual(place_name({"city": None, "region": "", "country": "Japan"}), "Japan")
        self.assertEqual(place_name({}), "Unknown location")


@patch("envdash.report.current_weather", return_value=WEATHER)
class BuildReportTest(unittest.TestCase):
    @patch("envdash.report.fetch_device", return_value=DEVICE)
    @patch("envdash.report.locate_ip", return_value=LOCATION)
    def test_ip_site(self, locate_ip, fetch_device, current_weather):
        report = build_report("8.8.8.8")
        locate_ip.assert_called_once_with("8.8.8.8")
        current_weather.assert_called_once_with(37.4, -122.08)
        self.assertEqual(report["place"], "Mountain View, California, United States")
        self.assertEqual(report["device"]["hostname"], "edge-rtr-01")
        self.assertEqual(report["status"], "GO")

    @patch("envdash.report.fetch_device", return_value=DEVICE)
    @patch("envdash.report.geocode", return_value={**LOCATION, "ip": None, "city": "Manila"})
    def test_city_site(self, geocode, fetch_device, current_weather):
        report = build_report("  Manila ")
        geocode.assert_called_once_with("Manila")
        self.assertEqual(report["site"], "Manila")

    @patch("envdash.report.fetch_device")
    @patch("envdash.report.locate_ip", return_value=LOCATION)
    def test_blank_site_uses_own_ip(self, locate_ip, fetch_device, current_weather):
        report = build_report("", include_device=False)
        locate_ip.assert_called_once_with("")
        fetch_device.assert_not_called()
        self.assertEqual(report["site"], "8.8.8.8")

    @patch("envdash.report.fetch_device", side_effect=DeviceError("Could not reach router"))
    @patch("envdash.report.locate_ip", return_value=LOCATION)
    def test_device_failure_does_not_stop_report(self, locate_ip, fetch_device, current_weather):
        report = build_report("8.8.8.8")
        self.assertIsNone(report["device"])
        self.assertEqual(report["device_error"], "Could not reach router")
        self.assertEqual(report["status"], "GO")


class MarkdownTest(unittest.TestCase):
    def report(self, **extra):
        base = {
            "site": "8.8.8.8",
            "place": "Mountain View, California, United States",
            "weather": WEATHER,
            "device": DEVICE,
            "device_error": None,
            "status": "GO",
            "advice": ["Conditions are fine for on-site work."],
            "checked_at": "2026-12-10 14:05",
        }
        return {**base, **extra}

    def test_contains_sections(self):
        text = to_markdown(self.report())
        self.assertIn("**GO**", text)
        self.assertIn("Mainly clear", text)
        self.assertIn("edge-rtr-01", text)
        self.assertIn("1/2 interfaces up", text)

    def test_device_error(self):
        text = to_markdown(self.report(device=None, device_error="timed out"))
        self.assertIn("unavailable (timed out)", text)
