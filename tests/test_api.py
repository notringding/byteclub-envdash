import unittest
from unittest.mock import patch

import requests

from envdash.api import ApiError, get_json
from tests.helpers import response


@patch("envdash.api.time.sleep")
@patch("envdash.api.requests.get")
class GetJsonTest(unittest.TestCase):
    def test_returns_parsed_json(self, get, sleep):
        get.return_value = response(data={"ok": True})
        self.assertEqual(get_json("https://example.com"), {"ok": True})
        sleep.assert_not_called()

    def test_retries_on_server_error(self, get, sleep):
        get.side_effect = [response(503), response(data={"ok": True})]
        self.assertEqual(get_json("https://example.com"), {"ok": True})
        self.assertEqual(get.call_count, 2)

    def test_gives_up_after_retries(self, get, sleep):
        get.return_value = response(429)
        with self.assertRaises(ApiError):
            get_json("https://example.com", retries=2)
        self.assertEqual(get.call_count, 3)

    def test_client_error_is_not_retried(self, get, sleep):
        get.return_value = response(404)
        with self.assertRaises(ApiError):
            get_json("https://example.com")
        self.assertEqual(get.call_count, 1)

    def test_connection_error(self, get, sleep):
        get.side_effect = requests.ConnectionError("offline")
        with self.assertRaisesRegex(ApiError, "Could not reach"):
            get_json("https://example.com", retries=1)

    def test_invalid_json(self, get, sleep):
        get.return_value = response(data=ValueError("bad json"))
        with self.assertRaisesRegex(ApiError, "did not return JSON"):
            get_json("https://example.com")

    def test_uses_timeout(self, get, sleep):
        get.return_value = response(data={})
        get_json("https://example.com")
        self.assertIn("timeout", get.call_args.kwargs)
