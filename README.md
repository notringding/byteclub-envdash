# Multi-API Environment Status Dashboard

Before a network engineer goes out to provision a site, it helps to know what they are walking into. This app pulls together three sources into one site check:

- **Where the site is**, from an IP address (ipapi.co, falling back to ipwho.is) or a city name (Open-Meteo Geocoding)
- **What the weather is doing there right now**, from the Open-Meteo Forecast API
- **How the site's router is doing**, read over NETCONF from a Cisco IOS XE device (hostname, version and interface status), with RESTCONF over HTTPS as a fallback when the NETCONF port can't be reached

From that it gives a **GO / CAUTION / HOLD** call with the reasons, such as a thunderstorm, strong winds, heavy rain, high heat or interfaces that are enabled but down. The report can be viewed in the terminal or a web dashboard and sent to a Webex room.

Every push to GitHub is tested by a Jenkins pipeline, which posts the build result to the same Webex room.

All external calls use HTTPS (NETCONF runs over SSH), and every response is parsed from JSON or XML.

## Team

| Member | Role | Owns |
| --- | --- | --- |
| John Edcel B. Lansigan | Scrum Leader | CLI, report and integration (`main.py`, `report.py`) |
| Lorenz James M. Morales | Recorder | Weather and geocoding (`weather.py`) |
| Marc Jherald V. Marcelo | Developer | IP geolocation and dashboard display (`geo.py`, `display.py`, `web.py`) |
| Miguel Andre F. Naguit | QA / CI | Unit tests and Jenkins pipeline (`tests/`, `Jenkinsfile`, `jenkins/`) |
| Lee Joseph J. Caceres | QA / Error Handling | Error handling, Webex and NETCONF (`api.py`, `webex.py`, `device.py`) |

## Requirements

- Python 3.10 or newer
- Internet access (port 443 for the APIs and RESTCONF, port 830 for NETCONF)
- A Webex bot token and room ID if you want to send reports
- An IOS XE device with NETCONF or RESTCONF enabled, such as the Cisco DevNet Catalyst 8000 Always-On sandbox, for the device check

## Setup

```bash
git clone https://github.com/notringding/byteclub-envdash.git
cd byteclub-envdash
python -m venv .venv
```

Activate the virtual environment:

```bash
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
```

Install the packages:

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

Copy `.env.example` to `.env` and fill in your own values. The `.env` file is ignored by Git, so tokens and passwords never get committed.

| Variable | What it is |
| --- | --- |
| `WEBEX_TOKEN` | Access token of the Webex bot |
| `WEBEX_ROOM_ID` | ID of the room the bot posts to (the bot must be a member) |
| `NETCONF_HOST` | Address of the IOS XE device |
| `NETCONF_PORT` | NETCONF port, usually `830` |
| `NETCONF_USER` / `NETCONF_PASS` | Device login (also used for RESTCONF) |
| `RESTCONF_PORT` | RESTCONF port for the fallback, usually `443` |

## Usage

Check a site by IP address or city name:

```bash
python -m envdash 8.8.8.8
python -m envdash "Quezon City"
```

Leave the site blank to check the network you are on:

```bash
python -m envdash
```

Skip the router check:

```bash
python -m envdash Manila --no-device
```

Send the report to the Webex room:

```bash
python -m envdash Manila --webex
```

Open the web dashboard at http://127.0.0.1:5000:

```bash
python -m envdash --web
```

The device check tries NETCONF first. If port 830 can't be reached, it reads the same YANG data over RESTCONF, and the report shows which method was used. If neither works, the report still shows the location and weather, with the reason for the failure in the device section. Invalid IPs, private addresses, unknown places, API outages and rate limits all return a clear message instead of a crash.

## Project structure

```
envdash/
  api.py           shared HTTPS client with timeouts, retries and error handling
  geo.py           IP geolocation (ipapi.co with ipwho.is fallback)
  weather.py       Open-Meteo geocoding and current weather
  device.py        device check: NETCONF with ncclient, RESTCONF fallback
  report.py        builds the site report and the GO / CAUTION / HOLD call
  display.py       terminal tables
  web.py           Flask dashboard
  webex.py         Webex message sender
  ci_notify.py     posts Jenkins build results to Webex
  main.py          command-line entry point
tests/             unit tests (every external call is mocked)
jenkins/           Docker setup for the Jenkins server
Jenkinsfile        CI pipeline
```

## Testing

```bash
flake8
python -m unittest discover -s tests -t . -v
```

The tests mock every HTTP and NETCONF call, so they run offline and give the same result on any machine.

## CI/CD with Jenkins

Jenkins runs in Docker using the files in `jenkins/`. The image adds Python to the official Jenkins LTS image:

```bash
cd jenkins
docker compose up -d --build
```

The pipeline in `Jenkinsfile` runs on every push:

1. **Install**: creates a virtual environment and installs the requirements
2. **Lint**: runs `flake8`
3. **Test**: runs the unit tests

Builds are started by a GitHub webhook, with SCM polling every minute as a backup. After each build, `ci_notify.py` posts the result to Webex, with the branch, commit, author and a link to the build. The Webex token and room ID are stored as Jenkins credentials (`webex-token` and `webex-room-id`), never in the repository.

## APIs used

| API | Used for | Docs |
| --- | --- | --- |
| ipapi.co | IP geolocation | https://ipapi.co/api/ |
| ipwho.is | IP geolocation fallback | https://ipwho.is/ |
| Open-Meteo Geocoding | City name to coordinates | https://open-meteo.com/en/docs/geocoding-api |
| Open-Meteo Forecast | Current weather | https://open-meteo.com/en/docs |
| Webex Messages | Posting reports and build results | https://developer.webex.com/docs/api/v1/messages |
| NETCONF (Cisco IOS XE) | Hostname, version and interface status | https://developer.cisco.com/docs/ios-xe/ |
| RESTCONF (Cisco IOS XE) | Same data over HTTPS when NETCONF is unreachable | https://developer.cisco.com/docs/ios-xe/ |

## Limitations

- Weather comes from Open-Meteo's model data, not an on-site sensor.
- IP geolocation is approximate, usually down to the city or ISP level.
- The device check reads data only; it does not change any configuration.
- SSH host key checking and RESTCONF certificate checking are turned off so the code works with lab sandboxes. A production setup should verify both.
- The free API tiers have rate limits.
