from unittest.mock import MagicMock


def response(status=200, data=None, text=""):
    resp = MagicMock()
    resp.status_code = status
    resp.text = text
    if isinstance(data, Exception):
        resp.json.side_effect = data
    else:
        resp.json.return_value = data if data is not None else {}
    return resp


LOCATION = {
    "ip": "8.8.8.8",
    "city": "Mountain View",
    "region": "California",
    "country": "United States",
    "latitude": 37.4,
    "longitude": -122.08,
    "timezone": "America/Los_Angeles",
    "isp": "Google LLC",
    "source": "ipapi.co",
}

WEATHER = {
    "time": "2026-12-10 14:00",
    "temperature": 29.0,
    "feels_like": 32.1,
    "humidity": 70,
    "precipitation": 0.0,
    "wind_speed": 10.0,
    "wind_gusts": 20.0,
    "code": 1,
    "condition": "Mainly clear",
}

DEVICE = {
    "hostname": "edge-rtr-01",
    "version": "17.12",
    "interfaces": [
        {
            "name": "GigabitEthernet1",
            "description": "WAN",
            "ipv4": "10.10.20.48",
            "admin": "up",
            "oper": "up",
        },
        {
            "name": "GigabitEthernet2",
            "description": "",
            "ipv4": "",
            "admin": "down",
            "oper": "down",
        },
    ],
}
