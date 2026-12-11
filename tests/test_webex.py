import os
import unittest
from unittest.mock import patch

import requests

from envdash.api import ApiError
from envdash.webex import send
from tests.helpers import response


class SendTest(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_requires_credentials(self):
        with self.assertRaisesRegex(ApiError, "WEBEX_TOKEN"):
            send("hello")

    @patch("envdash.webex.requests.post")
    def test_posts_markdown(self, post):
        post.return_value = response(200, {"id": "msg-1"})
        self.assertEqual(send("**hi**", token="abc", room_id="room-1"), "msg-1")
        kwargs = post.call_args.kwargs
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer abc")
        self.assertEqual(kwargs["json"], {"roomId": "room-1", "markdown": "**hi**"})

    @patch("envdash.webex.requests.post")
    def test_bad_token(self, post):
        post.return_value = response(401, text="Unauthorized")
        with self.assertRaisesRegex(ApiError, "401"):
            send("hi", token="bad", room_id="room-1")

    @patch("envdash.webex.requests.post", side_effect=requests.Timeout("slow"))
    def test_unreachable(self, post):
        with self.assertRaisesRegex(ApiError, "Could not reach Webex"):
            send("hi", token="abc", room_id="room-1")
