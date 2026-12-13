from colorama import Fore, Style, init
from tabulate import tabulate

COLORS = {"GO": Fore.GREEN, "CAUTION": Fore.YELLOW, "HOLD": Fore.RED}


def paint(text, color):
    return f"{color}{text}{Style.RESET_ALL}"


def blank(value, unit=""):
    return "-" if value is None or value == "" else f"{value}{unit}"


def location_rows(loc):
    return [
        ["IP address", blank(loc.get("ip"))],
        ["City", blank(loc.get("city"))],
        ["Region", blank(loc.get("region"))],
        ["Country", blank(loc.get("country"))],
        ["Coordinates", f"{loc.get('latitude')}, {loc.get('longitude')}"],
        ["Timezone", blank(loc.get("timezone"))],
        ["ISP", blank(loc.get("isp"))],
        ["Source", loc.get("source")],
    ]


def weather_rows(w):
    return [
        ["Condition", w["condition"]],
        ["Temperature", blank(w["temperature"], " °C")],
        ["Feels like", blank(w["feels_like"], " °C")],
        ["Humidity", blank(w["humidity"], "%")],
        ["Precipitation", blank(w["precipitation"], " mm")],
        ["Wind", blank(w["wind_speed"], " km/h")],
        ["Gusts", blank(w["wind_gusts"], " km/h")],
        ["Observed", blank(w["time"])],
    ]


def interface_rows(interfaces):
    rows = []
    for i in interfaces:
        oper = paint(i["oper"], Fore.GREEN if i["oper"] == "up" else Fore.RED)
        rows.append([i["name"], blank(i["ipv4"]), i["admin"], oper, blank(i["description"])])
    return rows


def section(title, rows, headers=()):
    print(f"\n{Style.BRIGHT}{title}{Style.RESET_ALL}")
    print(tabulate(rows, headers=headers, tablefmt="rounded_outline"))


def show(report):
    init()
    status = report["status"]
    print(f"\n{Style.BRIGHT}Site check: {report['place']}{Style.RESET_ALL}  ({report['site']})")
    print(f"Status: {paint(status, COLORS[status] + Style.BRIGHT)}")
    for text in report["advice"]:
        print(f"  - {text}")
    section("Location", location_rows(report["location"]))
    section("Weather", weather_rows(report["weather"]))
    device = report.get("device")
    if device:
        section(
            f"Device: {device['hostname']} (IOS XE {device['version']}) via {device.get('method', 'NETCONF')}",
            interface_rows(device["interfaces"]),
            headers=["Interface", "IPv4", "Admin", "Oper", "Description"],
        )
    elif report.get("device_error"):
        print(f"\n{Style.BRIGHT}Device{Style.RESET_ALL}\n{paint(report['device_error'], Fore.YELLOW)}")
    print(f"\nChecked {report['checked_at']}\n")
