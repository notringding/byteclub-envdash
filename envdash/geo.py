import ipaddress

from .api import ApiError, get_json


def is_ip(value):
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


def check_ip(ip):
    if not is_ip(ip):
        raise ValueError(f"{ip} is not a valid IP address")
    if not ipaddress.ip_address(ip).is_global:
        raise ValueError(f"{ip} is a private or reserved address and has no public location")


def from_ipapi(ip):
    url = f"https://ipapi.co/{ip}/json/" if ip else "https://ipapi.co/json/"
    data = get_json(url)
    if data.get("error"):
        raise ApiError(data.get("reason", "ipapi.co lookup failed"))
    return {
        "ip": data.get("ip", ip),
        "city": data.get("city"),
        "region": data.get("region"),
        "country": data.get("country_name"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": data.get("timezone"),
        "isp": data.get("org"),
        "source": "ipapi.co",
    }


def from_ipwho(ip):
    data = get_json(f"https://ipwho.is/{ip}")
    if not data.get("success", False):
        raise ApiError(data.get("message", "ipwho.is lookup failed"))
    return {
        "ip": data.get("ip", ip),
        "city": data.get("city"),
        "region": data.get("region"),
        "country": data.get("country"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": (data.get("timezone") or {}).get("id"),
        "isp": (data.get("connection") or {}).get("isp"),
        "source": "ipwho.is",
    }


def locate_ip(ip=""):
    if ip:
        check_ip(ip)
    try:
        return from_ipapi(ip)
    except ApiError:
        return from_ipwho(ip)
