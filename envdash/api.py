import time

import requests

TIMEOUT = 8
HEADERS = {"User-Agent": "byteclub-envdash/1.0"}


class ApiError(Exception):
    pass


def get_json(url, params=None, retries=2):
    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
        except requests.RequestException as exc:
            if attempt == retries:
                raise ApiError(f"Could not reach {url}: {exc}") from exc
        else:
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt == retries:
                    raise ApiError(f"{url} returned {resp.status_code}")
            elif resp.status_code >= 400:
                raise ApiError(f"{url} returned {resp.status_code}")
            else:
                try:
                    return resp.json()
                except ValueError as exc:
                    raise ApiError(f"{url} did not return JSON") from exc
        time.sleep(attempt + 1)
