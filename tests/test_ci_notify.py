import unittest
from unittest.mock import patch

from envdash.api import ApiError
from envdash.ci_notify import build_message, main

ENV = {
    "JOB_NAME": "envdash",
    "BUILD_NUMBER": "12",
    "GIT_BRANCH": "origin/main",
    "GIT_COMMIT": "3f9a1c27be0d",
    "COMMIT_MSG": "Add NETCONF device check",
    "COMMIT_AUTHOR": "InDaBottleLee",
    "BUILD_URL": "http://localhost:8080/job/envdash/12/",
}


class BuildMessageTest(unittest.TestCase):
    def test_success(self):
        text = build_message("SUCCESS", ENV)
        self.assertIn("envdash #12: PASSED", text)
        self.assertIn("3f9a1c2 Add NETCONF device check", text)
        self.assertIn("InDaBottleLee", text)
        self.assertIn("Open in Jenkins", text)

    def test_failure(self):
        self.assertIn("#12: FAILURE", build_message("FAILURE", ENV))

    def test_missing_values(self):
        text = build_message("SUCCESS", {})
        self.assertIn("Build #?", text)
        self.assertNotIn("Open in Jenkins", text)


class MainTest(unittest.TestCase):
    @patch("envdash.ci_notify.send", return_value="msg-1")
    def test_sends(self, send):
        self.assertEqual(main(["SUCCESS"]), 0)
        send.assert_called_once()

    @patch(
        "envdash.ci_notify.send",
        side_effect=ApiError("WEBEX_TOKEN and WEBEX_ROOM_ID must be set"),
    )
    def test_send_failure(self, send):
        self.assertEqual(main(["FAILURE"]), 1)
