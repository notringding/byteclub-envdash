import io
import unittest
from contextlib import redirect_stdout

from envdash.display import show
from tests.helpers import DEVICE, LOCATION, WEATHER

REPORT = {
    "site": "8.8.8.8",
    "place": "Mountain View, California, United States",
    "location": LOCATION,
    "weather": WEATHER,
    "device": DEVICE,
    "device_error": None,
    "status": "GO",
    "advice": ["Conditions are fine for on-site work."],
    "checked_at": "2026-12-10 14:05",
}


class ShowTest(unittest.TestCase):
    def render(self, report):
        out = io.StringIO()
        with redirect_stdout(out):
            show(report)
        return out.getvalue()

    def test_full_report(self):
        text = self.render(REPORT)
        expected_items = (
            "Mountain View",
            "Google LLC",
            "Mainly clear",
            "29.0 °C",
            "edge-rtr-01",
            "GigabitEthernet1",
        )
        for expected in expected_items:
            self.assertIn(expected, text)

    def test_device_error(self):
        text = self.render({**REPORT, "device": None, "device_error": "Could not reach router"})
        self.assertIn("Could not reach router", text)
        self.assertNotIn("GigabitEthernet1", text)
