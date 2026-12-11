import argparse
import sys

from dotenv import load_dotenv

from .api import ApiError
from .display import show
from .report import build_report, to_markdown
from .webex import send


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="envdash",
        description="Check a site's location, weather and network device before provisioning.",
    )
    parser.add_argument(
        "site",
        nargs="?",
        default="",
        help="IP address or city name (blank checks this network)",
    )
    parser.add_argument("--webex", action="store_true", help="send the report to the Webex room")
    parser.add_argument("--no-device", action="store_true", help="skip the NETCONF device check")
    parser.add_argument("--web", action="store_true", help="start the web dashboard")
    parser.add_argument("--port", type=int, default=5000, help="port for the web dashboard")
    return parser.parse_args(argv)


def main(argv=None):
    load_dotenv()
    args = parse_args(argv)
    if args.web:
        from .web import app
        app.run(port=args.port)
        return 0
    try:
        report = build_report(args.site, include_device=not args.no_device)
    except (ApiError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    show(report)
    if args.webex:
        try:
            send(to_markdown(report))
        except ApiError as exc:
            print(f"Webex: {exc}", file=sys.stderr)
            return 1
        print("Report sent to the Webex room.")
    return 0
