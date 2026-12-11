from flask import Flask, render_template, request

from .api import ApiError
from .report import build_report, to_markdown
from .webex import send

app = Flask(__name__)


def run_check(site):
    try:
        return build_report(site), None
    except (ApiError, ValueError) as exc:
        return None, str(exc)


@app.get("/")
def index():
    if "site" not in request.args:
        return render_template("index.html", site="", report=None, error=None, notice=None)
    site = request.args.get("site", "").strip()
    report, error = run_check(site)
    return render_template("index.html", site=site, report=report, error=error, notice=None)


@app.post("/webex")
def to_webex():
    site = request.form.get("site", "").strip()
    report, error = run_check(site)
    notice = None
    if report:
        try:
            send(to_markdown(report))
            notice = "Report sent to the Webex room."
        except ApiError as exc:
            error = str(exc)
    return render_template("index.html", site=site, report=report, error=error, notice=notice)
