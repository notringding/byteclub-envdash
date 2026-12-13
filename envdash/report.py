from datetime import datetime

from .device import DeviceError, fetch_device
from .geo import is_ip, locate_ip
from .weather import current_weather, geocode

RANK = {"GO": 0, "CAUTION": 1, "HOLD": 2}
RAIN = set(range(51, 68)) | {80, 81}
HEAVY_RAIN = {65, 67, 82}


def place_name(location):
    parts = []
    for part in (location.get("city"), location.get("region"), location.get("country")):
        if part and part not in parts:
            parts.append(part)
    return ", ".join(parts) or "Unknown location"


def resolve_site(site):
    if not site or is_ip(site):
        return locate_ip(site)
    return geocode(site)


def weather_checks(weather):
    checks = []
    code = weather.get("code") or 0
    wind = weather.get("wind_speed") or 0
    gusts = weather.get("wind_gusts") or 0
    rain = weather.get("precipitation") or 0
    temp = weather.get("temperature") or 0
    if code >= 95:
        checks.append(("HOLD", "Thunderstorm in the area. Postpone outdoor and rooftop work."))
    if gusts >= 60 or wind >= 40:
        checks.append(("HOLD", "Strong winds. Avoid tower, pole or rooftop installs."))
    if code in HEAVY_RAIN or rain >= 7.6:
        checks.append(("CAUTION", "Heavy rain. Protect equipment and check the site for flooding."))
    elif code in RAIN:
        checks.append(("CAUTION", "Rain at the site. Keep equipment covered while moving it in."))
    if temp >= 35:
        checks.append(("CAUTION", "High heat. Check cooling for outdoor cabinets and racks."))
    return checks


def device_checks(device):
    if not device:
        return []
    down = [i["name"] for i in device["interfaces"] if i["admin"] == "up" and i["oper"] == "down"]
    if down:
        return [("CAUTION", f"{device['hostname']} has interfaces enabled but down: {', '.join(down)}.")]
    return []


def assess(weather, device=None):
    checks = weather_checks(weather) + device_checks(device)
    if not checks:
        return "GO", ["Conditions are fine for on-site work."]
    status = max((level for level, _ in checks), key=RANK.get)
    return status, [text for _, text in checks]


def build_report(site="", include_device=True):
    site = (site or "").strip()
    location = resolve_site(site)
    weather = current_weather(location["latitude"], location["longitude"])
    report = {
        "site": site or location.get("ip") or "this network",
        "place": place_name(location),
        "location": location,
        "weather": weather,
        "device": None,
        "device_error": None,
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    if include_device:
        try:
            report["device"] = fetch_device()
        except DeviceError as exc:
            report["device_error"] = str(exc)
    report["status"], report["advice"] = assess(weather, report["device"])
    return report


def to_markdown(report):
    w = report["weather"]
    lines = [
        f"**Site check: {report['place']}** ({report['site']}) - **{report['status']}**",
        f"- Weather: {w['condition']}, {w['temperature']} °C (feels like {w['feels_like']} °C), "
        f"humidity {w['humidity']}%, wind {w['wind_speed']} km/h",
    ]
    device = report.get("device")
    if device:
        up = sum(1 for i in device["interfaces"] if i["oper"] == "up")
        method = device.get("method", "NETCONF")
        lines.append(f"- Device: {device['hostname']} (IOS XE {device['version']}) via {method}, "
                     f"{up}/{len(device['interfaces'])} interfaces up")
    elif report.get("device_error"):
        lines.append(f"- Device: unavailable ({report['device_error']})")
    lines += [f"- {text}" for text in report["advice"]]
    lines.append(f"_Checked {report['checked_at']}_")
    return "\n".join(lines)
