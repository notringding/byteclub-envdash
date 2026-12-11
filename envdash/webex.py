import os

import requests

from .api import ApiError

MESSAGES_URL = "https://webexapis.com/v1/messages"


def send(markdown, token=None, room_id=None):
    token = token or os.getenv("WEBEX_TOKEN")
    room_id = room_id or os.getenv("WEBEX_ROOM_ID")
    if not token or not room_id:
        raise ApiError("WEBEX_TOKEN and WEBEX_ROOM_ID must be set")
    try:
        resp = requests.post(
            MESSAGES_URL,
            headers={"Authorization": f"Bearer {token}"},
            json={"roomId": room_id, "markdown": markdown},
            timeout=10,
        )
    except requests.RequestException as exc:
        raise ApiError(f"Could not reach Webex: {exc}") from exc
    if resp.status_code != 200:
        raise ApiError(f"Webex returned {resp.status_code}: {resp.text[:200]}")
    return resp.json().get("id")
