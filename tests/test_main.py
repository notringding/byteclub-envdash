import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from envdash.api import ApiError
from envdash.main import main, parse_args
from tests.test_display import REPORT


@patch("envdash.main.load_dotenv")
class MainTest(unittest.TestCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_parse_args(self, load_dotenv):
        args = parse_args(["Manila", "--webex", "--no-device"])
        self.assertEqual(args.site, "Manila")
        self.assertTrue(args.webex)
        self.assertTrue(args.no_device)

    @patch("envdash.main.build_report", return_value=REPORT)
    def test_prints_report(self, build_report, load_dotenv):
        code, out, _ = self.run_main(["8.8.8.8"])
        self.assertEqual(code, 0)
        self.assertIn("Mountain View", out)
        build_report.assert_called_once_with("8.8.8.8", include_device=True)

    @patch("envdash.main.build_report", side_effect=ValueError("8.8.8 is not a valid IP address"))
    def test_bad_input(self, build_report, load_dotenv):
        code, _, err = self.run_main(["8.8.8"])
        self.assertEqual(code, 1)
        self.assertIn("not a valid IP", err)

    @patch("envdash.main.send", return_value="msg-1")
    @patch("envdash.main.build_report", return_value=REPORT)
    def test_sends_to_webex(self, build_report, send, load_dotenv):
        code, out, _ = self.run_main(["8.8.8.8", "--webex"])
        self.assertEqual(code, 0)
        send.assert_called_once()
        self.assertIn("sent to the Webex room", out)

    @patch("envdash.main.send", side_effect=ApiError("Webex returned 401"))
    @patch("envdash.main.build_report", return_value=REPORT)
    def test_webex_failure(self, build_report, send, load_dotenv):
        code, _, err = self.run_main(["8.8.8.8", "--webex"])
        self.assertEqual(code, 1)
        self.assertIn("401", err)
