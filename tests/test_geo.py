import unittest
from unittest.mock import patch

from envdash.api import ApiError
from envdash.geo import from_ipapi, from_ipwho, is_ip, locate_ip

IPAPI = {
    "ip": "8.8.8.8",
    "city": "Mountain View",
    "region": "California",
    "country_name": "United States",
    "latitude": 37.4,
    "longitude": -122.08,
    "timezone": "America/Los_Angeles",
    "org": "GOOGLE",
}
IPWHO = {
    "success": True,
    "ip": "8.8.8.8",
    "city": "Mountain View",
    "region": "California",
    "country": "United States",
    "latitude": 37.4,
    "longitude": -122.08,
    "timezone": {"id": "America/Los_Angeles"},
    "connection": {"isp": "Google LLC"},
}


class IpCheckTest(unittest.TestCase):
    def test_is_ip(self):
        self.assertTrue(is_ip("8.8.8.8"))
        self.assertTrue(is_ip("2001:4860:4860::8888"))
        self.assertFalse(is_ip("Manila"))
        self.assertFalse(is_ip("999.1.1.1"))

    def test_rejects_invalid_ip(self):
        with self.assertRaises(ValueError):
            locate_ip("300.1.1.1")

    def test_rejects_private_ip(self):
        with self.assertRaisesRegex(ValueError, "private"):
            locate_ip("192.168.1.10")


@patch("envdash.geo.get_json")
class LookupTest(unittest.TestCase):
    def test_ipapi_fields(self, get_json):
        get_json.return_value = IPAPI
        loc = from_ipapi("8.8.8.8")
        self.assertEqual(loc["country"], "United States")
        self.assertEqual(loc["isp"], "GOOGLE")
        self.assertEqual(loc["source"], "ipapi.co")
        get_json.assert_called_with("https://ipapi.co/8.8.8.8/json/")

    def test_ipapi_own_address(self, get_json):
        get_json.return_value = IPAPI
        from_ipapi("")
        get_json.assert_called_with("https://ipapi.co/json/")

    def test_ipapi_error_body(self, get_json):
        get_json.return_value = {"error": True, "reason": "RateLimited"}
        with self.assertRaisesRegex(ApiError, "RateLimited"):
            from_ipapi("8.8.8.8")

    def test_ipwho_fields(self, get_json):
        get_json.return_value = IPWHO
        loc = from_ipwho("8.8.8.8")
        self.assertEqual(loc["timezone"], "America/Los_Angeles")
        self.assertEqual(loc["isp"], "Google LLC")
        self.assertEqual(loc["source"], "ipwho.is")

    def test_ipwho_failure(self, get_json):
        get_json.return_value = {"success": False, "message": "Invalid IP address"}
        with self.assertRaises(ApiError):
            from_ipwho("8.8.8.8")

    def test_falls_back_to_ipwho(self, get_json):
        get_json.side_effect = [ApiError("ipapi.co down"), IPWHO]
        loc = locate_ip("8.8.8.8")
        self.assertEqual(loc["source"], "ipwho.is")
        self.assertEqual(get_json.call_count, 2)
