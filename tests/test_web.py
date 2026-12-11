import unittest
from unittest.mock import patch

from envdash.api import ApiError
from envdash.web import app
from tests.test_display import REPORT


class WebTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_page(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Check site", page.data)

    @patch("envdash.web.build_report", return_value=REPORT)
    def test_check_site(self, build_report):
        page = self.client.get("/?site=8.8.8.8")
        build_report.assert_called_once_with("8.8.8.8")
        self.assertIn(b"Mountain View", page.data)
        self.assertIn(b"edge-rtr-01", page.data)

    @patch("envdash.web.build_report", side_effect=ValueError("No place called 'zzz' was found"))
    def test_shows_error(self, build_report):
        page = self.client.get("/?site=zzz")
        self.assertIn(b"No place called", page.data)

    @patch("envdash.web.send", return_value="msg-1")
    @patch("envdash.web.build_report", return_value=REPORT)
    def test_send_to_webex(self, build_report, send):
        page = self.client.post("/webex", data={"site": "8.8.8.8"})
        send.assert_called_once()
        self.assertIn(b"Report sent to the Webex room", page.data)

    @patch("envdash.web.send", side_effect=ApiError("WEBEX_TOKEN and WEBEX_ROOM_ID must be set"))
    @patch("envdash.web.build_report", return_value=REPORT)
    def test_webex_error(self, build_report, send):
        page = self.client.post("/webex", data={"site": "8.8.8.8"})
        self.assertIn(b"WEBEX_TOKEN", page.data)
